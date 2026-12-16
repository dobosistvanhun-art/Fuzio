#include "devices.h"

#include <QDBusMetaType>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <fcntl.h>
#include <unistd.h>

QDBusArgument &operator<<(QDBusArgument &a, const Role &r) {
    a.beginStructure();
    a << r.role << r.name << r.present << r.dev;
    a.endStructure();
    return a;
}
const QDBusArgument &operator>>(const QDBusArgument &a, Role &r) {
    a.beginStructure();
    a >> r.role >> r.name >> r.present >> r.dev;
    a.endStructure();
    return a;
}
QDBusArgument &operator<<(QDBusArgument &a, const Mount &m) {
    a.beginStructure();
    a << m.name << m.path;
    a.endStructure();
    return a;
}
const QDBusArgument &operator>>(const QDBusArgument &a, Mount &m) {
    a.beginStructure();
    a >> m.name >> m.path;
    a.endStructure();
    return a;
}

void Devices::registerTypes() {
    qDBusRegisterMetaType<Role>();
    qDBusRegisterMetaType<RoleList>();
    qDBusRegisterMetaType<Mount>();
    qDBusRegisterMetaType<MountList>();
}

static QString env(const char *name, const QString &def) {
    return qEnvironmentVariableIsSet(name) ? qEnvironmentVariable(name) : def;
}

// a kv-formátum (fusion.kv): „kulcs = érték” sorok, # megjegyzés
static QMap<QString, QString> kvRead(const QString &path) {
    QMap<QString, QString> out;
    QFile f(path);
    if (!f.open(QIODevice::ReadOnly)) return out;
    for (const QString &raw : QString::fromUtf8(f.readAll()).split('\n')) {
        const QString l = raw.trimmed();
        if (l.isEmpty() || l.startsWith('#')) continue;
        const int i = l.indexOf('=');
        if (i > 0) out.insert(l.left(i).trimmed(), l.mid(i + 1).trimmed());
    }
    return out;
}

Devices::Devices(std::function<void(const QVariantMap &)> update, QObject *parent) : QObject(parent), m_update(std::move(update)) {
    m_rolesDir = env("FUSION_DEVICES_ROLES", "/usr/lib/fusion/devices/roles");
    m_devDir = env("FUSION_DEV", "/dev/fusion");
    m_mediaDir = env("FUSION_MEDIA_DIR", "/run/media/" + env("FUSION_MEDIA_USER", "fusion"));
    m_props = {{"Roles", QVariant::fromValue(RoleList())}, {"Media", QVariant::fromValue(MountList())}};
    m_debounce.setSingleShot(true);
    m_debounce.setInterval(150);                 // a udev több linket / eseményt ír egymás után — egyszer olvasunk
    connect(&m_debounce, &QTimer::timeout, this, &Devices::refresh);
    connect(&m_watch, &QFileSystemWatcher::directoryChanged, this, &Devices::schedule);
    // a csatolások változása: a /proc/self/mounts POLLPRI-t jelez (a QSocketNotifier „Exception” típusa)
    m_mountsFd = ::open("/proc/self/mounts", O_RDONLY | O_CLOEXEC);
    if (m_mountsFd >= 0) {
        m_mounts = new QSocketNotifier(m_mountsFd, QSocketNotifier::Exception, this);
        connect(m_mounts, &QSocketNotifier::activated, this, &Devices::schedule);
    }
    rewatch();
    refresh();
}

Devices::~Devices() {
    if (m_mountsFd >= 0) ::close(m_mountsFd);
}

void Devices::schedule() { m_debounce.start(); }

// a /dev/fusion figyelése; amíg nincs meg, a /dev (ott jelenik meg); a szerepek mappája (új .role fájl)
void Devices::rewatch() {
    const QStringList want = QFileInfo(m_devDir).isDir()
        ? QStringList{m_devDir, m_rolesDir} : QStringList{QFileInfo(m_devDir).path(), m_rolesDir};
    const QStringList have = m_watch.directories();
    for (const QString &d : have)
        if (!want.contains(d)) m_watch.removePath(d);
    for (const QString &d : want)
        if (!have.contains(d) && QFileInfo(d).isDir()) m_watch.addPath(d);
}

void Devices::refresh() {
    rewatch();
    RoleList roles;
    const QStringList files = QDir(m_rolesDir).entryList({"*.role"}, QDir::Files, QDir::Name);
    for (const QString &f : files) {
        const auto kv = kvRead(m_rolesDir + "/" + f);
        const QString role = kv.value("role");
        if (role.isEmpty()) continue;
        const QString link = m_devDir + "/" + role;
        const QFileInfo fi(link);
        const bool present = fi.exists();                       // a link célja létezik
        roles.append({role, kv.value("name", role), present, present ? QFileInfo(fi.canonicalFilePath()).fileName() : QString()});
    }
    MountList media;
    QFile mounts("/proc/self/mounts");
    if (mounts.open(QIODevice::ReadOnly)) {
        const QStringList lines = QString::fromUtf8(mounts.readAll()).split('\n');
        for (const QString &l : lines) {
            const QStringList p = l.split(' ');
            if (p.size() < 2) continue;
            QString mp = p[1];
            mp.replace("\\040", " ");
            if (mp.startsWith(m_mediaDir + "/")) media.append({QFileInfo(mp).fileName(), mp});
        }
    }
    m_props["Roles"] = QVariant::fromValue(roles);
    m_props["Media"] = QVariant::fromValue(media);
    m_update(m_props);
}
