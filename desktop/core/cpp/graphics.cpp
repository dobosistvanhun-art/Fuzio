#include "graphics.h"

#include <QDBusMetaType>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QHash>
#include <QSocketNotifier>
#include <linux/netlink.h>
#include <sys/socket.h>
#include <unistd.h>

QDBusArgument &operator<<(QDBusArgument &a, const Gpu &g) {
    a.beginStructure();
    a << g.card << g.driver << g.pciId << g.bootVga;
    a.endStructure();
    return a;
}
const QDBusArgument &operator>>(const QDBusArgument &a, Gpu &g) {
    a.beginStructure();
    a >> g.card >> g.driver >> g.pciId >> g.bootVga;
    a.endStructure();
    return a;
}
QDBusArgument &operator<<(QDBusArgument &a, const Output &o) {
    a.beginStructure();
    a << o.name << o.card << o.connected << o.enabled << o.mode;
    a.endStructure();
    return a;
}
const QDBusArgument &operator>>(const QDBusArgument &a, Output &o) {
    a.beginStructure();
    a >> o.name >> o.card >> o.connected >> o.enabled >> o.mode;
    a.endStructure();
    return a;
}

void Graphics::registerTypes() {
    qDBusRegisterMetaType<Gpu>();
    qDBusRegisterMetaType<GpuList>();
    qDBusRegisterMetaType<Output>();
    qDBusRegisterMetaType<OutputList>();
}

static QString env(const char *name, const QString &def) {
    return qEnvironmentVariableIsSet(name) ? qEnvironmentVariable(name) : def;
}

static QString readLine(const QString &path) {
    QFile f(path);
    if (!f.open(QIODevice::ReadOnly)) return {};
    return QString::fromUtf8(f.readLine()).trimmed();
}

// a fusion-hwprobe display.env-je: KULCS='érték' sorok (shell-idézés: '…', a ' maga '\'')
static QHash<QString, QString> readEnv(const QString &path) {
    QHash<QString, QString> out;
    QFile f(path);
    if (!f.open(QIODevice::ReadOnly)) return out;
    for (const QString &raw : QString::fromUtf8(f.readAll()).split('\n')) {
        const int i = raw.indexOf('=');
        if (i <= 0 || raw.startsWith('#')) continue;
        QString v = raw.mid(i + 1).trimmed();
        if (v.size() >= 2 && v.startsWith('\'') && v.endsWith('\'')) v = v.mid(1, v.size() - 2).replace("'\\''", "'");
        out.insert(raw.left(i).trimmed(), v);
    }
    return out;
}

Graphics::Graphics(std::function<void(const QVariantMap &)> update, QObject *parent) : QObject(parent), m_update(std::move(update)) {
    m_sys = env("FUSION_CORE_SYSFS", "/sys");
    m_hwDir = env("FUSION_CORE_RUN", "/run/fusion") + "/hardware";
    m_debounce.setSingleShot(true);
    m_debounce.setInterval(300);       // egy monitor bedugása több jelzés (csatlakozók, kártya) — egyszer olvasunk
    connect(&m_debounce, &QTimer::timeout, this, &Graphics::refresh);
    connect(&m_watch, &QFileSystemWatcher::directoryChanged, this, &Graphics::schedule);
    connect(&m_watch, &QFileSystemWatcher::fileChanged, this, &Graphics::schedule);
    m_udevFd = ::socket(AF_NETLINK, SOCK_DGRAM | SOCK_NONBLOCK | SOCK_CLOEXEC, NETLINK_KOBJECT_UEVENT);
    if (m_udevFd >= 0) {
        sockaddr_nl sa{};
        sa.nl_family = AF_NETLINK;
        sa.nl_groups = 2;              // a udev feldolgozott jelzései
        if (::bind(m_udevFd, reinterpret_cast<sockaddr *>(&sa), sizeof sa) == 0) {
            auto *sn = new QSocketNotifier(m_udevFd, QSocketNotifier::Read, this);
            connect(sn, &QSocketNotifier::activated, this, [this]() {
                char buf[16384];
                bool drm = false;
                for (;;) {
                    const ssize_t n = ::recv(m_udevFd, buf, sizeof buf, 0);
                    if (n <= 0) break;
                    if (QByteArray::fromRawData(buf, int(n)).contains("SUBSYSTEM=drm")) drm = true;
                }
                if (drm) schedule();
            });
        } else {
            qWarning("fusiond-cpp: Graphics: nincs udev-figyelés — a kijelzők csak a Refresh-re frissülnek");
        }
    }
    rewatch();
    refresh();
}

Graphics::~Graphics() {
    if (m_udevFd >= 0) ::close(m_udevFd);
}

void Graphics::schedule() { m_debounce.start(); }

// a display.env mappája (a fusion-hwprobe ideiglenes fájlból nevezi át → a mappa változik), amíg nincs meg: a szülője
void Graphics::rewatch() {
    const QString want = QFileInfo(m_hwDir).isDir() ? m_hwDir : QFileInfo(m_hwDir).path();
    const QStringList have = m_watch.directories();
    for (const QString &d : have)
        if (d != want) m_watch.removePath(d);
    if (!have.contains(want) && QFileInfo(want).isDir()) m_watch.addPath(want);
}

void Graphics::refresh() {
    rewatch();
    const auto e = readEnv(m_hwDir + "/display.env");
    const QString drm = m_sys + "/class/drm";
    GpuList gpus;
    OutputList outs;
    const QStringList entries = QDir(drm).entryList(QDir::Dirs | QDir::NoDotAndDotDot | QDir::System, QDir::Name);
    for (const QString &n : entries) {
        if (!n.startsWith("card")) continue;
        const QString d = drm + "/" + n;
        const int dash = n.indexOf('-');
        if (dash < 0) {                                   // card0: a kártya
            const QString dev = d + "/device";
            const QString vendor = readLine(dev + "/vendor").remove("0x"), device = readLine(dev + "/device").remove("0x");
            gpus.append({n, QFileInfo(QFileInfo(dev + "/driver").symLinkTarget()).fileName(),
                         vendor.isEmpty() ? QString() : vendor + ":" + device, readLine(dev + "/boot_vga") == "1"});
        } else {                                          // card0-eDP-1: egy csatlakozó
            Output o;
            o.card = n.left(dash);
            o.name = n.mid(dash + 1);
            o.connected = readLine(d + "/status") == "connected";
            o.enabled = readLine(d + "/enabled") == "enabled";
            if (o.connected) o.mode = readLine(d + "/modes");
            outs.append(o);
        }
    }
    int connected = 0;
    for (const Output &o : outs) connected += o.connected ? 1 : 0;
    m_props = {{"Profile", e.value("FUSION_DISPLAY_PROFILE")},
               {"ProfileName", e.value("FUSION_DISPLAY_PROFILE_NAME")},
               {"Status", e.value("FUSION_DISPLAY_STATUS")},
               {"DriverState", e.value("FUSION_DISPLAY_DRIVER_STATE")},
               {"XorgDriver", e.value("FUSION_DISPLAY_XORG_DRIVER")},
               {"Message", e.value("FUSION_DISPLAY_MESSAGE")},
               {"Gpus", QVariant::fromValue(gpus)},
               {"Outputs", QVariant::fromValue(outs)},
               {"ConnectedOutputs", connected}};
    m_update(m_props);
}
