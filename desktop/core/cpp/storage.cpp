#include "storage.h"

#include <QDBusMetaType>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QHash>
#include <fcntl.h>
#include <linux/netlink.h>
#include <sys/socket.h>
#include <sys/statvfs.h>
#include <unistd.h>

QDBusArgument &operator<<(QDBusArgument &a, const Volume &v) {
    a.beginStructure();
    a << v.device << v.name << v.fstype << v.mountpoint << v.kind << v.size << v.free << v.readonly;
    a.endStructure();
    return a;
}
const QDBusArgument &operator>>(const QDBusArgument &a, Volume &v) {
    a.beginStructure();
    a >> v.device >> v.name >> v.fstype >> v.mountpoint >> v.kind >> v.size >> v.free >> v.readonly;
    a.endStructure();
    return a;
}

void Storage::registerTypes() {
    qDBusRegisterMetaType<Volume>();
    qDBusRegisterMetaType<VolumeList>();
}

static QString env(const char *name, const QString &def) {
    return qEnvironmentVariableIsSet(name) ? qEnvironmentVariable(name) : def;
}

static QString readLine(const QString &path) {
    QFile f(path);
    if (!f.open(QIODevice::ReadOnly)) return {};
    return QString::fromUtf8(f.readLine()).trimmed();
}

// a udev-adatbázis „E:KULCS=érték” sorai
static QHash<QString, QString> udevProps(const QString &path) {
    QHash<QString, QString> out;
    QFile f(path);
    if (!f.open(QIODevice::ReadOnly)) return out;
    for (const QByteArray &raw : f.readAll().split('\n')) {
        if (!raw.startsWith("E:")) continue;
        const int i = raw.indexOf('=');
        if (i > 2) out.insert(QString::fromUtf8(raw.mid(2, i - 2)), QString::fromUtf8(raw.mid(i + 1)));
    }
    return out;
}

// a udev „\x20” kódolása (ID_FS_LABEL_ENC) → szöveg
static QString udevDecode(const QString &s) {
    QByteArray out;
    const QByteArray b = s.toUtf8();
    for (int i = 0; i < b.size(); ++i) {
        if (b[i] == '\\' && i + 3 < b.size() && b[i + 1] == 'x') {
            bool ok = false;
            const int c = b.mid(i + 2, 2).toInt(&ok, 16);
            if (ok) { out.append(char(c)); i += 3; continue; }
        }
        out.append(b[i]);
    }
    return QString::fromUtf8(out);
}

// a /proc/self/mounts csatolási pontjainak kódolása (\040 = szóköz …)
static QString mountDecode(const QString &s) {
    QByteArray out;
    const QByteArray b = s.toUtf8();
    for (int i = 0; i < b.size(); ++i) {
        if (b[i] == '\\' && i + 3 < b.size()) {
            bool ok = false;
            const int c = b.mid(i + 1, 3).toInt(&ok, 8);
            if (ok) { out.append(char(c)); i += 3; continue; }
        }
        out.append(b[i]);
    }
    return QString::fromUtf8(out);
}

Storage::Storage(std::function<void(const QVariantMap &)> update, QObject *parent) : QObject(parent), m_update(std::move(update)) {
    m_sys = env("FUSION_CORE_SYSFS", "/sys");
    m_udev = env("FUSION_CORE_UDEV", "/run/udev/data");
    m_run = env("FUSION_CORE_RUN", "/run/fusion");
    m_mounts = env("FUSION_CORE_MOUNTS", "/proc/self/mounts");
    m_media = env("FUSION_MEDIA_DIR", "/run/media/" + env("FUSION_MEDIA_USER", "fusion"));
    m_props = {{"Volumes", QVariant::fromValue(VolumeList())}};
    m_debounce.setSingleShot(true);
    m_debounce.setInterval(300);       // egy pendrive bedugása több udev-jelzés (lemez, partíciók) — egyszer olvasunk
    connect(&m_debounce, &QTimer::timeout, this, &Storage::refresh);
    m_freeTimer.setInterval(60000);    // a szabad hely: percenként (jelzés csak változáskor)
    connect(&m_freeTimer, &QTimer::timeout, this, &Storage::refresh);
    m_freeTimer.start();
    m_mountsFd = ::open("/proc/self/mounts", O_RDONLY | O_CLOEXEC);
    if (m_mountsFd >= 0) {
        auto *sn = new QSocketNotifier(m_mountsFd, QSocketNotifier::Exception, this);
        connect(sn, &QSocketNotifier::activated, this, &Storage::schedule);
    }
    // a udev feldolgozott jelzései (2. csoport): ekkorra a /run/udev/data már frissült
    m_udevFd = ::socket(AF_NETLINK, SOCK_DGRAM | SOCK_NONBLOCK | SOCK_CLOEXEC, NETLINK_KOBJECT_UEVENT);
    if (m_udevFd >= 0) {
        sockaddr_nl sa{};
        sa.nl_family = AF_NETLINK;
        sa.nl_groups = 2;
        if (::bind(m_udevFd, reinterpret_cast<sockaddr *>(&sa), sizeof sa) == 0) {
            auto *sn = new QSocketNotifier(m_udevFd, QSocketNotifier::Read, this);
            connect(sn, &QSocketNotifier::activated, this, [this]() {
                char buf[16384];
                bool block = false;
                for (;;) {
                    const ssize_t n = ::recv(m_udevFd, buf, sizeof buf, 0);
                    if (n <= 0) break;
                    if (QByteArray::fromRawData(buf, int(n)).contains("SUBSYSTEM=block")) block = true;
                }
                if (block) schedule();
            });
        } else {
            qWarning("fusiond-cpp: Storage: nincs udev-figyelés — a kötetek csak csatoláskor és percenként frissülnek");
        }
    }
    refresh();
}

Storage::~Storage() {
    if (m_mountsFd >= 0) ::close(m_mountsFd);
    if (m_udevFd >= 0) ::close(m_udevFd);
}

void Storage::schedule() { m_debounce.start(); }

void Storage::refresh() {
    // csatolások: eszköznév → (csatolási pont, csak olvasható)
    QHash<QString, QPair<QString, bool>> mounted;
    QFile mf(m_mounts);
    if (mf.open(QIODevice::ReadOnly)) {
        for (const QString &l : QString::fromUtf8(mf.readAll()).split('\n')) {
            const QStringList p = l.split(' ');
            if (p.size() < 4 || !p[0].startsWith("/dev/")) continue;
            QString dev = p[0];
            const QFileInfo fi(dev);
            if (fi.isSymLink()) dev = fi.canonicalFilePath();
            const QString name = QFileInfo(dev).fileName();
            if (!mounted.contains(name))            // az első csatolás számít (a bind-csatolások utána jönnek)
                mounted.insert(name, {mountDecode(p[1]), p[3].split(',').contains("ro")});
        }
    }
    const QString boot = readLine(m_run + "/boot-disk");
    static const QStringList skipFs = {"swap", "crypto_LUKS", "LVM2_member", "linux_raid_member", "squashfs", "erofs"};
    VolumeList vols;
    const QStringList disks = QDir(m_sys + "/block").entryList(QDir::Dirs | QDir::NoDotAndDotDot, QDir::Name);
    for (const QString &disk : disks) {
        if (disk.startsWith("loop") || disk.startsWith("ram") || disk.startsWith("zram") || disk.startsWith("dm-")) continue;
        const QString dpath = m_sys + "/block/" + disk;
        const auto dprops = udevProps(m_udev + "/b" + readLine(dpath + "/dev"));
        const bool removable = readLine(dpath + "/removable") == "1" || dprops.value("ID_BUS") == "usb"
                               || disk.startsWith("mmcblk");
        // a partíciók; ha nincs egy sem, maga a lemez (pl. partíció nélkül formázott pendrive)
        QStringList parts;
        for (const QString &e : QDir(dpath).entryList(QDir::Dirs | QDir::NoDotAndDotDot, QDir::Name))
            if (QFileInfo::exists(dpath + "/" + e + "/partition")) parts << e;
        QStringList nodes = parts.isEmpty() ? QStringList{QString()} : parts;
        for (const QString &part : nodes) {
            const QString ppath = part.isEmpty() ? dpath : dpath + "/" + part;
            const QString name = part.isEmpty() ? disk : part;
            const auto pr = part.isEmpty() ? dprops : udevProps(m_udev + "/b" + readLine(ppath + "/dev"));
            const QString fstype = pr.value("ID_FS_TYPE");
            if (fstype.isEmpty() || skipFs.contains(fstype)) continue;
            const QString partlabel = pr.value("ID_PART_ENTRY_NAME");
            const auto mnt = mounted.value(name);
            Volume v;
            v.device = "/dev/" + name;
            v.fstype = fstype;
            v.mountpoint = mnt.first;
            v.readonly = mnt.second || readLine(ppath + "/ro") == "1";
            v.size = readLine(ppath + "/size").toULongLong() * 512;
            if (partlabel == "FUSION_DATA" || v.mountpoint == "/data") {
                v.kind = "data";
                v.name = "DATA";
            } else {
                if (disk == boot || partlabel.startsWith("FUSION_")) continue;     // a Fúzió saját lemeze
                v.kind = removable ? "removable" : "internal";
                const QString label = pr.contains("ID_FS_LABEL_ENC") ? udevDecode(pr.value("ID_FS_LABEL_ENC"))
                                                                     : pr.value("ID_FS_LABEL");
                v.name = !label.isEmpty() ? label : !partlabel.isEmpty() ? partlabel : name;
            }
            if (!v.mountpoint.isEmpty()) {
                struct statvfs st {};
                if (::statvfs(QFile::encodeName(v.mountpoint).constData(), &st) == 0) {
                    v.free = qulonglong(st.f_bavail) * st.f_frsize;
                    if (v.size == 0) v.size = qulonglong(st.f_blocks) * st.f_frsize;
                }
            }
            vols.append(v);
        }
    }
    m_props["Volumes"] = QVariant::fromValue(vols);
    m_update(m_props);
}
