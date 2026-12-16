// Fusion Core — Storage modul (0.0.97, C++): a kötetek (belső és cserélhető partíciók, a DATA) a lemezekből
// (/sys/block), a udev adatbázisából (/run/udev/data: címke, fájlrendszer, GPT-név, busz) és a csatolásokból.
// Események: a udev feldolgozott jelzései (netlink, 2. csoport — a udev-adatbázis már kész, mire megjönnek) a block
// alrendszerre, a csatolások változása (POLLPRI a /proc/self/mounts-on); a szabad hely 60 mp-enként.
#pragma once
#include <QDBusArgument>
#include <QObject>
#include <QSocketNotifier>
#include <QTimer>
#include <QVariantMap>
#include <functional>

struct Volume {
    QString device, name, fstype, mountpoint, kind;   // kind: "data" | "removable" | "internal"
    qulonglong size = 0, free = 0;
    bool readonly = false;
    bool operator==(const Volume &o) const {
        return device == o.device && name == o.name && fstype == o.fstype && mountpoint == o.mountpoint && kind == o.kind
               && size == o.size && free == o.free && readonly == o.readonly;
    }
};
Q_DECLARE_METATYPE(Volume)
using VolumeList = QList<Volume>;
Q_DECLARE_METATYPE(VolumeList)

class Storage : public QObject {
    Q_OBJECT
public:
    explicit Storage(std::function<void(const QVariantMap &)> update, QObject *parent = nullptr);
    ~Storage() override;
    QVariantMap current() const { return m_props; }
    static void registerTypes();
public slots:
    void refresh();
    void schedule();

private:
    std::function<void(const QVariantMap &)> m_update;
    QVariantMap m_props;
    QString m_sys, m_udev, m_run, m_mounts, m_media;
    QTimer m_debounce, m_freeTimer;
    int m_mountsFd = -1, m_udevFd = -1;
};
