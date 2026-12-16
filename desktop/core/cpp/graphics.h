// Fusion Core — Graphics modul (0.0.100, C++): a Hardware Layer döntése (a kijelzőprofil, a meghajtó állapota —
// /run/fusion/hardware/display.env, a fusion-hwprobe írja), a grafikus kártyák (/sys/class/drm/card*) és a kijelző-
// csatlakozók (eDP, HDMI, DP …: csatlakoztatva-e, a javasolt felbontás). Események: a udev feldolgozott jelzései a drm
// alrendszerre (monitor be / ki: HOTPLUG=1), a display.env változása (inotify). Lekérdező időzítő nincs.
// A GPU-órajel nem szerepel: a nouveau a debugfs-ben adja, az root-jog (a Core felhasználói szolgáltatás).
#pragma once
#include <QDBusArgument>
#include <QFileSystemWatcher>
#include <QObject>
#include <QTimer>
#include <QVariantMap>
#include <functional>

struct Gpu {
    QString card, driver, pciId;   // pl. "card0", "nouveau", "10de:0ff6"
    bool bootVga = false;
    bool operator==(const Gpu &o) const { return card == o.card && driver == o.driver && pciId == o.pciId && bootVga == o.bootVga; }
};
Q_DECLARE_METATYPE(Gpu)
using GpuList = QList<Gpu>;
Q_DECLARE_METATYPE(GpuList)

struct Output {
    QString name, card;            // pl. "eDP-1", "card0"
    bool connected = false, enabled = false;
    QString mode;                  // a javasolt (első) mód, pl. "1920x1080"; "": nincs csatlakoztatva
    bool operator==(const Output &o) const {
        return name == o.name && card == o.card && connected == o.connected && enabled == o.enabled && mode == o.mode;
    }
};
Q_DECLARE_METATYPE(Output)
using OutputList = QList<Output>;
Q_DECLARE_METATYPE(OutputList)

class Graphics : public QObject {
    Q_OBJECT
public:
    explicit Graphics(std::function<void(const QVariantMap &)> update, QObject *parent = nullptr);
    ~Graphics() override;
    QVariantMap current() const { return m_props; }
    static void registerTypes();
public slots:
    void refresh();
    void schedule();

private:
    void rewatch();
    std::function<void(const QVariantMap &)> m_update;
    QVariantMap m_props;
    QString m_sys, m_hwDir;
    QFileSystemWatcher m_watch;
    QTimer m_debounce;
    int m_udevFd = -1;
};
