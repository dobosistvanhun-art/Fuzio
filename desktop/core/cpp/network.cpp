#include "network.h"

#include <QDBusArgument>
#include <QDBusMessage>
#include <QDBusMetaType>
#include <QDBusObjectPath>
#include <QDBusPendingCallWatcher>
#include <QDBusPendingReply>
#include <QDBusServiceWatcher>
#include <QDir>
#include <QFile>
#include <arpa/inet.h>
#include <ifaddrs.h>
#include <linux/netlink.h>
#include <linux/rtnetlink.h>
#include <net/if.h>
#include <sys/socket.h>
#include <unistd.h>

static const QString IWD = QStringLiteral("net.connman.iwd");
static const QString AGENT_PATH = QStringLiteral("/org/fusionos/Core/SignalAgent");
static const QString AGENT_IF = QStringLiteral("net.connman.iwd.SignalLevelAgent");
static const QList<qint16> THRESHOLDS = {-60, -67, -74, -82};   // → 4, 3, 2, 1 oszlop; alatta 0

QDBusArgument &operator<<(QDBusArgument &a, const Link &l) {
    a.beginStructure();
    a << l.name << l.state << l.ip;
    a.endStructure();
    return a;
}
const QDBusArgument &operator>>(const QDBusArgument &a, Link &l) {
    a.beginStructure();
    a >> l.name >> l.state >> l.ip;
    a.endStructure();
    return a;
}

void Network::registerTypes() {
    qDBusRegisterMetaType<Link>();
    qDBusRegisterMetaType<LinkList>();
    qDBusRegisterMetaType<QList<qint16>>();
}

static QString sysfsRoot() {
    return qEnvironmentVariableIsSet("FUSION_CORE_SYSFS") ? qEnvironmentVariable("FUSION_CORE_SYSFS") : QStringLiteral("/sys");
}
static QString rd(const QString &p) {
    QFile f(p);
    return f.open(QIODevice::ReadOnly) ? QString::fromUtf8(f.readAll()).trimmed() : QString();
}

Network::Network(std::function<void(const QVariantMap &)> update, QObject *parent)
    : QDBusVirtualObject(parent), m_update(std::move(update)), m_sys(QDBusConnection::systemBus()) {
    m_props = {{"Available", false}, {"WifiDevice", QString()}, {"WifiPowered", false}, {"WifiState", "unavailable"},
               {"Ssid", QString()}, {"SignalLevel", -1}, {"WifiIp", QString()},
               {"Wired", QVariant::fromValue(LinkList())}, {"Online", false}};
    m_debounce.setSingleShot(true);
    m_debounce.setInterval(80);                       // egy iwd-változás több jelzést küld — egyszer olvasunk újra
    connect(&m_debounce, &QTimer::timeout, this, &Network::reload);
    m_linkDebounce.setSingleShot(true);
    m_linkDebounce.setInterval(150);
    connect(&m_linkDebounce, &QTimer::timeout, this, [this]() { refreshLinks(); publish(); });
    m_signalPoll.setInterval(30000);
    connect(&m_signalPoll, &QTimer::timeout, this, &Network::pollSignal);

    if (m_sys.isConnected()) {
        m_sys.registerVirtualObject(AGENT_PATH, this);
        m_sys.connect(IWD, QString(), "org.freedesktop.DBus.Properties", "PropertiesChanged", this, SLOT(scheduleReload()));
        m_sys.connect(IWD, "/", "org.freedesktop.DBus.ObjectManager", "InterfacesAdded", this, SLOT(scheduleReload()));
        m_sys.connect(IWD, "/", "org.freedesktop.DBus.ObjectManager", "InterfacesRemoved", this, SLOT(scheduleReload()));
        auto *w = new QDBusServiceWatcher(IWD, m_sys, QDBusServiceWatcher::WatchForOwnerChange, this);
        connect(w, &QDBusServiceWatcher::serviceOwnerChanged, this, [this]() { m_agentStation.clear(); scheduleReload(); });
    }
    // rtnetlink: csatoló fel / le, IPv4-cím változása
    m_rtnl = ::socket(AF_NETLINK, SOCK_RAW | SOCK_NONBLOCK | SOCK_CLOEXEC, NETLINK_ROUTE);
    if (m_rtnl >= 0) {
        sockaddr_nl sa{};
        sa.nl_family = AF_NETLINK;
        sa.nl_groups = RTMGRP_LINK | RTMGRP_IPV4_IFADDR;
        if (::bind(m_rtnl, reinterpret_cast<sockaddr *>(&sa), sizeof sa) == 0) {
            m_rtnlNotifier = new QSocketNotifier(m_rtnl, QSocketNotifier::Read, this);
            connect(m_rtnlNotifier, &QSocketNotifier::activated, this, &Network::onLinkEvent);
        }
    }
    refreshLinks();
    reload();
}

void Network::scheduleReload() { m_debounce.start(); }

void Network::onLinkEvent() {
    char buf[8192];
    while (::recv(m_rtnl, buf, sizeof buf, 0) > 0) {}
    m_linkDebounce.start();
}

// IPv4-címek (getifaddrs — alfolyamat nélkül) és a vezetékes csatolók
void Network::refreshLinks() {
    QMap<QString, QString> ip;
    ifaddrs *list = nullptr;
    if (getifaddrs(&list) == 0) {
        for (ifaddrs *a = list; a; a = a->ifa_next) {
            if (!a->ifa_addr || a->ifa_addr->sa_family != AF_INET || ip.contains(a->ifa_name)) continue;
            char s[INET_ADDRSTRLEN] = {};
            inet_ntop(AF_INET, &reinterpret_cast<sockaddr_in *>(a->ifa_addr)->sin_addr, s, sizeof s);
            int prefix = 0;
            if (a->ifa_netmask) prefix = __builtin_popcount(reinterpret_cast<sockaddr_in *>(a->ifa_netmask)->sin_addr.s_addr);
            ip.insert(a->ifa_name, QString::fromLatin1(s) + "/" + QString::number(prefix));
        }
        freeifaddrs(list);
    }
    LinkList wired;
    const QString net = sysfsRoot() + "/class/net";
    for (const QString &n : QDir(net).entryList(QDir::Dirs | QDir::NoDotAndDotDot | QDir::System, QDir::Name)) {
        if (n == "lo" || !QFile::exists(net + "/" + n + "/device") || QFile::exists(net + "/" + n + "/wireless")) continue;
        wired.append({n, rd(net + "/" + n + "/operstate"), ip.value(n)});
    }
    m_props["Wired"] = QVariant::fromValue(wired);
    const QString dev = m_props.value("WifiDevice").toString();
    m_props["WifiIp"] = dev.isEmpty() ? QString() : ip.value(dev);
}

// az iwd teljes állapota (GetManagedObjects) — aszinkron; jelzésre vagy indításkor
void Network::reload() {
    if (!m_sys.isConnected()) { publish(); return; }
    auto call = QDBusMessage::createMethodCall(IWD, "/", "org.freedesktop.DBus.ObjectManager", "GetManagedObjects");
    auto *w = new QDBusPendingCallWatcher(m_sys.asyncCall(call, 5000), this);
    connect(w, &QDBusPendingCallWatcher::finished, this, [this](QDBusPendingCallWatcher *w) {
        QDBusMessage r = w->reply();
        w->deleteLater();
        if (r.type() != QDBusMessage::ReplyMessage || r.arguments().isEmpty()) {
            m_props["Available"] = false;
            m_props["WifiState"] = "unavailable";
            m_props["Ssid"] = QString();
            m_props["SignalLevel"] = -1;
            m_station.clear();
            publish();
            return;
        }
        // a{oa{sa{sv}}}
        QMap<QString, QMap<QString, QVariantMap>> objs;
        const QDBusArgument a = r.arguments().first().value<QDBusArgument>();
        a.beginMap();
        while (!a.atEnd()) {
            a.beginMapEntry();
            QDBusObjectPath path;
            a >> path;
            a.beginMap();
            while (!a.atEnd()) {
                a.beginMapEntry();
                QString iface;
                QVariantMap props;
                a >> iface >> props;
                objs[path.path()][iface] = props;
                a.endMapEntry();
            }
            a.endMap();
            a.endMapEntry();
        }
        a.endMap();

        QString station, device, state = "none", ssid;
        bool powered = false;
        for (auto it = objs.cbegin(); it != objs.cend(); ++it) {
            if (it.value().contains(IWD + ".Station") && station.isEmpty()) {
                station = it.key();
                const QVariantMap s = it.value().value(IWD + ".Station");
                const QVariantMap d = it.value().value(IWD + ".Device");
                device = d.value("Name").toString();
                powered = d.value("Powered").toBool();
                state = s.value("State").toString();
                const QString cn = s.value("ConnectedNetwork").value<QDBusObjectPath>().path();
                if (!cn.isEmpty()) ssid = objs.value(cn).value(IWD + ".Network").value("Name").toString();
            }
        }
        if (station.isEmpty()) {                        // nincs Station: kikapcsolt rádió vagy nincs eszköz
            for (auto it = objs.cbegin(); it != objs.cend(); ++it)
                if (it.value().contains(IWD + ".Device")) {
                    const QVariantMap d = it.value().value(IWD + ".Device");
                    device = d.value("Name").toString();
                    powered = d.value("Powered").toBool();
                    state = powered ? "none" : "off";
                    break;
                }
        }
        m_station = station;
        m_props["Available"] = true;
        m_props["WifiDevice"] = device;
        m_props["WifiPowered"] = powered;
        m_props["WifiState"] = state.isEmpty() ? "unknown" : state;
        m_props["Ssid"] = state == "connected" ? ssid : QString();
        if (state != "connected") { m_level = -1; m_agentStation.clear(); m_signalPoll.stop(); }
        else registerAgent();
        refreshLinks();
        publish();
    });
}

void Network::registerAgent() {
    if (m_station.isEmpty() || m_agentStation == m_station) return;
    auto call = QDBusMessage::createMethodCall(IWD, m_station, IWD + ".Station", "RegisterSignalLevelAgent");
    call << QVariant::fromValue(QDBusObjectPath(AGENT_PATH)) << QVariant::fromValue(THRESHOLDS);
    const QString st = m_station;
    auto *w = new QDBusPendingCallWatcher(m_sys.asyncCall(call, 5000), this);
    connect(w, &QDBusPendingCallWatcher::finished, this, [this, st](QDBusPendingCallWatcher *w) {
        QDBusMessage r = w->reply();
        w->deleteLater();
        if (r.type() == QDBusMessage::ReplyMessage || r.errorName() == "net.connman.iwd.AlreadyExists") {
            m_agentStation = st;
            m_agentOk = true;
            m_signalPoll.stop();
        } else {
            // az ügynök nem engedélyezett (D-Bus-szabály) — tartalék: 30 mp-enként a jelerősség
            qWarning("fusiond-cpp: az iwd jelerősség-ügynöke nem regisztrálható (%s) — 30 mp-es lekérdezés",
                     qPrintable(r.errorName()));
            m_agentOk = false;
            pollSignal();
            m_signalPoll.start();
        }
    });
}

// tartalék: a kapcsolt hálózat jelerőssége a GetOrderedNetworks-ből (a(on), 100 × dBm)
void Network::pollSignal() {
    if (m_station.isEmpty() || m_props.value("WifiState") != "connected") return;
    auto call = QDBusMessage::createMethodCall(IWD, m_station, IWD + ".Station", "GetOrderedNetworks");
    auto *w = new QDBusPendingCallWatcher(m_sys.asyncCall(call, 5000), this);
    connect(w, &QDBusPendingCallWatcher::finished, this, [this](QDBusPendingCallWatcher *w) {
        QDBusMessage r = w->reply();
        w->deleteLater();
        if (r.type() != QDBusMessage::ReplyMessage || r.arguments().isEmpty()) return;
        const QDBusArgument a = r.arguments().first().value<QDBusArgument>();
        int best = -100000;
        a.beginArray();
        bool first = true;
        while (!a.atEnd()) {
            QDBusObjectPath p;
            qint16 sig = 0;
            a.beginStructure();
            a >> p >> sig;
            a.endStructure();
            if (first) { best = sig; first = false; }   // az elsőt (a kapcsolt hálózat az iwd sorrendjében elöl van)
        }
        a.endArray();
        if (first) return;
        const double dbm = best / 100.0;
        int lv = 0;
        for (int i = 0; i < THRESHOLDS.size(); ++i)
            if (dbm >= THRESHOLDS[i]) { lv = 4 - i; break; }
        m_level = lv;
        publish();
    });
}

void Network::publish() {
    QVariantMap p = m_props;
    const bool connected = p.value("WifiState") == "connected";
    p["SignalLevel"] = connected ? m_level : -1;
    bool online = connected && !p.value("WifiIp").toString().isEmpty();
    for (const Link &l : p.value("Wired").value<LinkList>())
        if (l.state == "up" && !l.ip.isEmpty()) online = true;
    p["Online"] = online;
    m_props = p;
    m_update(p);
}

// --- a jelerősség-ügynök: Changed(o, y), Release(o) ---
QString Network::introspect(const QString &path) const {
    if (path != AGENT_PATH) return {};
    return "<interface name=\"net.connman.iwd.SignalLevelAgent\"><method name=\"Release\"><arg name=\"device\" type=\"o\" "
           "direction=\"in\"/></method><method name=\"Changed\"><arg name=\"device\" type=\"o\" direction=\"in\"/>"
           "<arg name=\"level\" type=\"y\" direction=\"in\"/></method></interface>";
}

bool Network::handleMessage(const QDBusMessage &msg, const QDBusConnection &conn) {
    if (msg.path() != AGENT_PATH || msg.interface() != AGENT_IF) return false;
    if (msg.member() == "Changed" && msg.arguments().size() >= 2) {
        const int idx = msg.arguments().at(1).toInt();     // 0: az első küszöb fölött (legerősebb)
        m_level = qBound(0, 4 - idx, 4);
        publish();
    } else if (msg.member() == "Release") {
        m_agentStation.clear();
    }
    if (!msg.isReplyRequired()) return true;
    conn.send(msg.createReply());
    return true;
}
