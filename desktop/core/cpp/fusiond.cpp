// fusiond — a Fusion Core munkamenet-szolgáltatása, C++-megvalósítás (B) — 0.0.93, első modulok: Power, Hardware.
// Ugyanaz a szerződés, mint a Python-változaté (desktop/core/dbus/org.fusionos.Core.xml, docs/api/core.md):
// a két változat összemérése (memória, indulás, ébresztések, késés) dönti el a Core nyelvét (az audit 2. lépése).
//
// Felépítés: egy QDBusVirtualObject kezeli a /org/fusionos/Core fát (Introspect, Properties.Get/GetAll, a metódusok),
// a változásokat PropertiesChanged jelzéssel közli. Események: a kernel uevent-jelzései (netlink) a power_supply
// alrendszerre; 60 mp-enként újraolvasás (becsült idő); a fő hőmérők 5, mind 30 mp-enként (jelzés csak 1 °C-nál).
// A gép leírása (Inventory) ritka: a `fusion hwinfo --json` kimenetét adja vissza (egy helyen legyen a leltár).
#include <QCoreApplication>
#include <QDBusArgument>
#include <QDBusConnection>
#include <QDBusConnectionInterface>
#include <QDBusMessage>
#include <QDBusMetaType>
#include <QDBusVariant>
#include <QDBusVirtualObject>
#include <QDir>
#include <QFile>
#include <QProcess>
#include <QSocketNotifier>
#include <QTimer>
#include <QVariantMap>
#include <functional>
#include <cmath>
#include "network.h"
#include "devices.h"
#include "storage.h"
#include "graphics.h"
#include "process.h"
#include <csignal>
#include <linux/netlink.h>
#include <sys/socket.h>
#include <unistd.h>

struct Temp {
    QString chip, label;
    double c = 0;
    bool operator==(const Temp &o) const { return chip == o.chip && label == o.label && std::fabs(c - o.c) < 0.99; }
};
Q_DECLARE_METATYPE(Temp)
using TempList = QList<Temp>;
Q_DECLARE_METATYPE(TempList)

QDBusArgument &operator<<(QDBusArgument &a, const Temp &t) {
    a.beginStructure();
    a << t.chip << t.label << t.c;
    a.endStructure();
    return a;
}
const QDBusArgument &operator>>(const QDBusArgument &a, Temp &t) {
    a.beginStructure();
    a >> t.chip >> t.label >> t.c;
    a.endStructure();
    return a;
}

static const QString BASE = QStringLiteral("/org/fusionos/Core");
static const QString IF_CORE = QStringLiteral("org.fusionos.Core");
static const QString IF_POWER = QStringLiteral("org.fusionos.Core.Power");
static const QString IF_HW = QStringLiteral("org.fusionos.Core.Hardware");
static const QString IF_NET = QStringLiteral("org.fusionos.Core.Network");
static const QString IF_DEV = QStringLiteral("org.fusionos.Core.Devices");
static const QString IF_STO = QStringLiteral("org.fusionos.Core.Storage");
static const QString IF_GFX = QStringLiteral("org.fusionos.Core.Graphics");
static const QString IF_PROC = QStringLiteral("org.fusionos.Core.Process");
static const QString IF_PROPS = QStringLiteral("org.freedesktop.DBus.Properties");

// a tesztekhez: hamis /sys (FUSION_CORE_SYSFS=/tmp/x/sys) — a Python-változat ugyanezt érti
static QString sysfs() {
    static const QString s = qEnvironmentVariableIsSet("FUSION_CORE_SYSFS") ? qEnvironmentVariable("FUSION_CORE_SYSFS")
                                                                             : QStringLiteral("/sys");
    return s;
}

static QString readFile(const QString &p) {
    QFile f(p);
    if (!f.open(QIODevice::ReadOnly)) return {};
    return QString::fromUtf8(f.readAll()).trimmed();
}
static long readLong(const QString &p, long def = -1) {
    bool ok = false;
    long v = readFile(p).toLong(&ok);
    return ok ? v : def;
}

static QString hm(int minutes) {
    int h = minutes / 60, m = minutes % 60;
    return h ? QStringLiteral("%1 ó %2 p").arg(h).arg(m, 2, 10, QLatin1Char('0')) : QStringLiteral("%1 p").arg(m);
}

// --- energiaellátás: ugyanaz a logika, mint a fusion.power (Python) ---
static QVariantMap readPower() {
    const QString ps = sysfs() + QStringLiteral("/class/power_supply");
    const QStringList entries = QDir(ps).entryList(QDir::Dirs | QDir::NoDotAndDotDot, QDir::Name);
    bool acKnown = false, ac = false;
    for (const QString &e : entries)
        if (readFile(ps + "/" + e + "/type") == QLatin1String("Mains")) {
            acKnown = true;
            ac = ac || readFile(ps + "/" + e + "/online") == QLatin1String("1");
        }
    for (const QString &e : entries) {
        const QString d = ps + "/" + e;
        if (readFile(d + "/type") != QLatin1String("Battery") || readFile(d + "/scope") == QLatin1String("Device") ||
            readFile(d + "/present") == QLatin1String("0"))
            continue;
        QString status = readFile(d + "/status");
        if (status.isEmpty()) status = QStringLiteral("Unknown");
        long now = readLong(d + "/energy_now"), full = readLong(d + "/energy_full"),
             design = readLong(d + "/energy_full_design"), rate = readLong(d + "/power_now");
        if (now < 0) {
            now = readLong(d + "/charge_now"); full = readLong(d + "/charge_full");
            design = readLong(d + "/charge_full_design"); rate = readLong(d + "/current_now");
        }
        long pct = readLong(d + "/capacity");
        if (pct < 0 && now >= 0 && full > 0) pct = std::lround(100.0 * now / full);
        if (pct > 100) pct = 100;
        int minutes = -1;
        if (rate > 0 && now >= 0) {
            if (status == QLatin1String("Discharging")) minutes = int(60.0 * now / rate);
            else if (status == QLatin1String("Charging") && full > 0) minutes = int(60.0 * std::max(0L, full - now) / rate);
            if (minutes > 48 * 60) minutes = -1;
        }
        int health = (full > 0 && design > 0) ? int(std::lround(100.0 * full / design)) : -1;
        static const QMap<QString, QString> state = {{"Charging", "charging"}, {"Discharging", "discharging"},
                                                     {"Full", "full"}, {"Not charging", "not-charging"}};
        static const QMap<QString, QString> text = {{"Charging", "töltődik"}, {"Discharging", "merül"},
                                                    {"Full", "feltöltve"}, {"Not charging", "nem tölt"}, {"Unknown", "ismeretlen"}};
        QString sum = (pct >= 0 ? QString::number(pct) + " %" : QStringLiteral("?")) + ", " + text.value(status, status.toLower());
        if (minutes >= 0) sum += (status == QLatin1String("Discharging") ? " — még " : " — tele: ") + hm(minutes);
        if (health >= 0) sum += QStringLiteral(", állapot: %1 % a gyárihoz képest").arg(health);
        return {{"HasBattery", true}, {"OnAc", acKnown && ac}, {"Percent", int(pct)},
                {"State", state.value(status, "unknown")}, {"Minutes", minutes}, {"Health", health}, {"Summary", sum}};
    }
    return {{"HasBattery", false}, {"OnAc", acKnown && ac}, {"Percent", -1}, {"State", "none"}, {"Minutes", -1},
            {"Health", -1}, {"Summary", QString()}};
}

// --- hőmérők (hwmon) ---
// --- hőmérők (hwmon) — 0.0.94: a lista (chip, címke, út) egyszer; 5 mp-enként csak a fő hőmérők (processzor-csomag,
// GPU), 30 mp-enként mind (a ZBook-mérés szerint minden sysfs-olvasás ébreszt; a coretemp magonként a processzort is)
struct Sensor { QString chip, label, path; };
struct Sensors {
    QList<Sensor> all, cpu, gpu;
    Sensors() {
        static const QStringList cpuChips = {"coretemp", "k10temp", "zenpower"};
        static const QStringList gpuChips = {"nouveau", "amdgpu", "radeon", "i915", "xe"};
        const QString base = sysfs() + QStringLiteral("/class/hwmon");
        const QStringList mons = QDir(base).entryList(QDir::Dirs | QDir::NoDotAndDotDot, QDir::Name);
        for (const QString &m : mons) {
            const QString d = base + "/" + m;
            QString chip = readFile(d + "/name");
            if (chip.isEmpty()) chip = m;
            const QStringList files = QDir(d).entryList({"temp*_input"}, QDir::Files, QDir::Name);
            for (const QString &f : files) {
                const QString n = f.left(f.size() - 6);
                QString label = readFile(d + "/" + n + "_label");
                all.append({chip, label.isEmpty() ? n : label, d + "/" + f});
            }
        }
        QList<Sensor> pkg;
        for (const Sensor &s : all) {
            if (cpuChips.contains(s.chip)) {
                cpu.append(s);
                if (s.label.startsWith("Package") || s.label.startsWith("Tdie") || s.label.startsWith("Tctl")) pkg.append(s);
            }
            if (gpuChips.contains(s.chip) && gpu.isEmpty()) gpu.append(s);
        }
        if (!pkg.isEmpty()) cpu = pkg;
    }
    static double c(const QString &path) {
        long v = readLong(path, 0);
        return v > 0 ? std::round(v / 100.0) / 10.0 : -1;
    }
    QVariantMap key() const {
        double cpuMax = -1, gpuMax = -1;
        for (const Sensor &s : cpu) cpuMax = std::max(cpuMax, c(s.path));
        for (const Sensor &s : gpu) gpuMax = std::max(gpuMax, c(s.path));
        return {{"CpuTemp", cpuMax < 0 ? -1 : int(std::lround(cpuMax))}, {"GpuTemp", gpuMax < 0 ? -1 : int(std::lround(gpuMax))}};
    }
    TempList full() const {
        TempList out;
        for (const Sensor &s : all) {
            double v = c(s.path);
            if (v >= 0) out.append({s.chip, s.label, v});
        }
        return out;
    }
};

static Sensors &sensors() {
    static Sensors s;
    return s;
}

static QVariantMap readTemps(bool full = true) {
    QVariantMap r = sensors().key();
    if (full) r.insert("Temperatures", QVariant::fromValue(sensors().full()));
    return r;
}

static QString fusionVersion() {
    for (const char *p : {"/etc/fusion-release", "/usr/lib/fusion/VERSION"}) {
        const QStringList lines = readFile(p).split('\n');
        for (const QString &l : lines)
            if (l.startsWith("FUSION_VERSION=")) return l.mid(15).remove('\'').remove('"').trimmed();
    }
    return QStringLiteral("fejlesztői");
}

class Core : public QDBusVirtualObject {
public:
    QMap<QString, QVariantMap> props;
    QString xml;
    std::function<void()> storageRefresh;      // a Storage.Refresh metódus (0.0.97)
    std::function<void()> graphicsRefresh;     // a Graphics.Refresh metódus (0.0.100)
    Process *process = nullptr;                // a Process metódusai (0.0.101)

    Core() {
        props[IF_CORE] = {{"Version", fusionVersion()}, {"ApiVersion", 1u}, {"Implementation", "cpp"},
                          {"Modules", QStringList{"Devices", "Graphics", "Hardware", "Network", "Power", "Process", "Storage"}}};
        props[IF_POWER] = readPower();
        props[IF_HW] = readTemps();
        // a szerződés: a program mellett (dbus/…, a képben is így van), különben a rögzített helyen
        const QStringList places = {QCoreApplication::applicationDirPath() + "/dbus/org.fusionos.Core.xml",
                                    QString::fromUtf8(FUSION_CORE_XML), QString::fromUtf8(FUSION_CORE_XML_SRC)};
        for (const QString &p : places) {
            QString x = readFile(p);
            if (!x.isEmpty()) { xml = x; break; }
        }
        if (xml.isEmpty()) qWarning("fusiond-cpp: nem található a szerződés (org.fusionos.Core.xml) — üres Introspect");
    }

    static QString ifaceForPath(const QString &path) {
        if (path == BASE) return IF_CORE;
        if (path == BASE + "/Power") return IF_POWER;
        if (path == BASE + "/Hardware") return IF_HW;
        if (path == BASE + "/Network") return IF_NET;
        if (path == BASE + "/Devices") return IF_DEV;
        if (path == BASE + "/Storage") return IF_STO;
        if (path == BASE + "/Graphics") return IF_GFX;
        if (path == BASE + "/Process") return IF_PROC;
        return {};
    }
    static QString pathForIface(const QString &iface) {
        return iface == IF_CORE ? BASE : iface == IF_POWER ? BASE + "/Power" : iface == IF_NET ? BASE + "/Network"
             : iface == IF_DEV ? BASE + "/Devices" : iface == IF_STO ? BASE + "/Storage"
             : iface == IF_GFX ? BASE + "/Graphics" : iface == IF_PROC ? BASE + "/Process" : BASE + "/Hardware";
    }

    // csak az adott úthoz tartozó felület (a teljes XML-ből kivágva) + a gyerek-csomópontok
    QString introspect(const QString &path) const override {
        const QString iface = ifaceForPath(path);
        QString out;
        if (!iface.isEmpty()) {
            int i = xml.indexOf("<interface name=\"" + iface + "\">");
            int j = xml.indexOf("</interface>", i);
            if (i >= 0 && j > i) out = xml.mid(i, j - i + 12);
        }
        if (path == BASE) out += "<node name=\"Power\"/><node name=\"Hardware\"/><node name=\"Network\"/><node name=\"Devices\"/><node name=\"Storage\"/><node name=\"Graphics\"/><node name=\"Process\"/>";
        if (path == "/org/fusionos") out += "<node name=\"Core\"/>";
        if (path == "/org") out += "<node name=\"fusionos\"/>";
        return out;
    }

    static QDBusVariant wrap(const QVariant &v) { return QDBusVariant(v); }

    bool handleMessage(const QDBusMessage &msg, const QDBusConnection &conn) override {
        const QString iface = ifaceForPath(msg.path());
        QDBusMessage reply;
        if (msg.interface() == IF_PROPS) {
            const QString target = msg.arguments().value(0).toString();
            if (target != iface || !props.contains(iface)) {
                reply = msg.createErrorReply("org.freedesktop.DBus.Error.UnknownInterface", target);
            } else if (msg.member() == "Get") {
                const QString name = msg.arguments().value(1).toString();
                if (!props[iface].contains(name)) reply = msg.createErrorReply("org.freedesktop.DBus.Error.UnknownProperty", name);
                else reply = msg.createReply(QVariant::fromValue(wrap(props[iface].value(name))));
            } else if (msg.member() == "GetAll") {
                QVariantMap m;
                for (auto it = props[iface].cbegin(); it != props[iface].cend(); ++it)
                    m.insert(it.key(), it.value());   // 0.0.99: a{sv} — a QtDBus maga teszi variánsba (a wrap kettőzte)
                reply = msg.createReply(QVariant::fromValue(m));
            } else {
                reply = msg.createErrorReply("org.freedesktop.DBus.Error.PropertyReadOnly", msg.member());
            }
        } else if (msg.interface() == iface || msg.interface().isEmpty()) {
            if (msg.member() == "Ping" && iface == IF_CORE) {
                reply = msg.createReply(QStringLiteral("cpp"));
            } else if (iface == IF_PROC && process && msg.member() == "Subscribe") {
                process->subscribe(msg.service());
                reply = msg.createReply();
            } else if (iface == IF_PROC && process && msg.member() == "Unsubscribe") {
                process->unsubscribe(msg.service());
                reply = msg.createReply();
            } else if (iface == IF_PROC && process && msg.member() == "Processes") {
                reply = msg.createReply(QVariant::fromValue(process->processes()));
            } else if (msg.member() == "Refresh" && iface == IF_GFX && graphicsRefresh) {
                graphicsRefresh();
                reply = msg.createReply();
            } else if (msg.member() == "Refresh" && iface == IF_STO && storageRefresh) {
                storageRefresh();
                reply = msg.createReply();
            } else if (msg.member() == "Refresh" && iface == IF_POWER) {
                update(IF_POWER, readPower(), conn);
                reply = msg.createReply();
            } else if (msg.member() == "Inventory" && iface == IF_HW) {
                QProcess p;
                p.start("fusion", {"hwinfo", "--json"});
                if (p.waitForFinished(15000) && p.exitCode() == 0)
                    reply = msg.createReply(QString::fromUtf8(p.readAllStandardOutput()).trimmed());
                else
                    reply = msg.createErrorReply("org.fusionos.Core.Error.Failed", "a fusion hwinfo nem futott le");
            } else {
                reply = msg.createErrorReply("org.fusionos.Core.Error.NotSupported", msg.member());
            }
        } else {
            return false;
        }
        conn.send(reply);
        return true;
    }

    void update(const QString &iface, const QVariantMap &fresh, const QDBusConnection &conn) {
        QVariantMap &old = props[iface];
        QVariantMap changed;
        for (auto it = fresh.cbegin(); it != fresh.cend(); ++it) {
            const QVariant &o = old.value(it.key());
            bool same;
            // 0.0.96: egy még nem ismert tulajdonság mindig beíródik (az üres egyedi lista — pl. Media = [] — a hiányzó
            // értékkel „egyenlő” lenne, és kimaradna a GetAll-ból)
            if (!old.contains(it.key())) same = false;
            else if (it.key() == "Temperatures") same = o.value<TempList>() == it.value().value<TempList>();
            else if (it.key() == "Wired") same = o.value<LinkList>() == it.value().value<LinkList>();
            else if (it.key() == "Roles") same = o.value<RoleList>() == it.value().value<RoleList>();
            else if (it.key() == "Media") same = o.value<MountList>() == it.value().value<MountList>();
            else if (it.key() == "Volumes") same = o.value<VolumeList>() == it.value().value<VolumeList>();
            else if (it.key() == "Gpus") same = o.value<GpuList>() == it.value().value<GpuList>();
            else if (it.key() == "Outputs") same = o.value<OutputList>() == it.value().value<OutputList>();
            else same = o == it.value();
            if (!same) { old[it.key()] = it.value(); changed.insert(it.key(), it.value()); }
        }
        if (changed.isEmpty()) return;
        QDBusMessage sig = QDBusMessage::createSignal(pathForIface(iface), IF_PROPS, "PropertiesChanged");
        sig << iface << changed << QStringList();
        conn.send(sig);
    }
};

int main(int argc, char **argv) {
    QCoreApplication app(argc, argv);
    qDBusRegisterMetaType<Temp>();
    qDBusRegisterMetaType<TempList>();
    std::signal(SIGTERM, [](int) { QCoreApplication::quit(); });
    std::signal(SIGINT, [](int) { QCoreApplication::quit(); });

    QDBusConnection bus = QDBusConnection::sessionBus();
    if (!bus.isConnected()) { qCritical("fusiond-cpp: nincs munkamenet-busz"); return 1; }
    Core core;
    if (!bus.registerVirtualObject(BASE, &core, QDBusConnection::SubPath)) { qCritical("fusiond-cpp: regisztrálás"); return 1; }
    if (!bus.registerService(IF_CORE)) {
        qCritical("fusiond-cpp: az org.fusionos.Core nevet már más birtokolja — kilépés");
        return 1;
    }

    // Network (0.0.95): az iwd és a kernel jelzéseire
    Network::registerTypes();
    Network network([&](const QVariantMap &p) { core.update(IF_NET, p, bus); });
    if (!core.props.contains(IF_NET)) core.props[IF_NET] = network.current();

    // Devices (0.0.96): eszközszerepek és meghajtók — inotify és a csatolások jelzése
    Devices::registerTypes();
    Devices devices([&](const QVariantMap &p) { core.update(IF_DEV, p, bus); });
    if (!core.props.contains(IF_DEV)) core.props[IF_DEV] = devices.current();

    // Storage (0.0.97): kötetek — a udev feldolgozott jelzései, a csatolások jelzése, a szabad hely percenként
    Storage::registerTypes();
    Storage storage([&](const QVariantMap &p) { core.update(IF_STO, p, bus); });
    if (!core.props.contains(IF_STO)) core.props[IF_STO] = storage.current();
    core.storageRefresh = [&]() { storage.refresh(); };

    // Graphics (0.0.100): a Hardware Layer döntése, a kártyák, a kijelző-csatlakozók — udev (drm) és inotify
    Graphics::registerTypes();
    Graphics graphics([&](const QVariantMap &p) { core.update(IF_GFX, p, bus); });
    if (!core.props.contains(IF_GFX)) core.props[IF_GFX] = graphics.current();
    core.graphicsRefresh = [&]() { graphics.refresh(); };

    // Process (0.0.101): terhelés és memória (csak feliratkozó mellett mér), folyamatlista hívásra
    Process::registerTypes();
    Process process([&](const QVariantMap &p) { core.update(IF_PROC, p, bus); }, bus);
    if (!core.props.contains(IF_PROC)) core.props[IF_PROC] = process.current();
    core.process = &process;

    // uevent: power_supply → azonnali újraolvasás
    int fd = ::socket(AF_NETLINK, SOCK_DGRAM | SOCK_NONBLOCK | SOCK_CLOEXEC, NETLINK_KOBJECT_UEVENT);
    QSocketNotifier *sn = nullptr;
    if (fd >= 0) {
        sockaddr_nl sa{};
        sa.nl_family = AF_NETLINK;
        sa.nl_groups = 1;
        if (::bind(fd, reinterpret_cast<sockaddr *>(&sa), sizeof sa) == 0) {
            sn = new QSocketNotifier(fd, QSocketNotifier::Read, &app);
            QObject::connect(sn, &QSocketNotifier::activated, [&]() {
                char buf[16384];
                bool power = false;
                for (;;) {
                    ssize_t n = ::recv(fd, buf, sizeof buf, 0);
                    if (n <= 0) break;
                    if (QByteArray::fromRawData(buf, int(n)).contains("SUBSYSTEM=power_supply")) power = true;
                }
                if (power) core.update(IF_POWER, readPower(), bus);
            });
        } else {
            qWarning("fusiond-cpp: nincs uevent-figyelés — csak időzítve frissít");
        }
    }
    QTimer powerTimer, tempTimer, tempFullTimer;
    QObject::connect(&powerTimer, &QTimer::timeout, [&]() { core.update(IF_POWER, readPower(), bus); });
    QObject::connect(&tempTimer, &QTimer::timeout, [&]() { core.update(IF_HW, readTemps(false), bus); });
    QObject::connect(&tempFullTimer, &QTimer::timeout, [&]() { core.update(IF_HW, readTemps(true), bus); });
    powerTimer.start(60000);
    tempTimer.start(5000);
    tempFullTimer.start(30000);
    int rc = app.exec();
    if (fd >= 0) ::close(fd);
    return rc;
}
