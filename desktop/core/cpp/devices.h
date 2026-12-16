// Fusion Core — Devices modul (0.0.96, C++; a jóváhagyott sorrendben a második új modul). Az eszközszerepek (lézer,
// 3D nyomtató és minden .role fájl; a udev a /dev/fusion/<szerep> linket hozza létre) és a csatolt meghajtók
// (/run/media/<felhasználó>/…) — események: inotify (a /dev/fusion és a szerepek mappája; amíg a /dev/fusion nincs
// meg, a /dev), a csatolások változása (poll POLLPRI a /proc/self/mounts-on). Lekérdező időzítő nincs.
#pragma once
#include <QDBusArgument>
#include <QFileSystemWatcher>
#include <QObject>
#include <QSocketNotifier>
#include <QTimer>
#include <QVariantMap>
#include <functional>

struct Role {
    QString role, name;
    bool present = false;
    QString dev;
    bool operator==(const Role &o) const { return role == o.role && name == o.name && present == o.present && dev == o.dev; }
};
Q_DECLARE_METATYPE(Role)
using RoleList = QList<Role>;
Q_DECLARE_METATYPE(RoleList)

struct Mount {
    QString name, path;
    bool operator==(const Mount &o) const { return name == o.name && path == o.path; }
};
Q_DECLARE_METATYPE(Mount)
using MountList = QList<Mount>;
Q_DECLARE_METATYPE(MountList)

class Devices : public QObject {
    Q_OBJECT
public:
    explicit Devices(std::function<void(const QVariantMap &)> update, QObject *parent = nullptr);
    ~Devices() override;
    QVariantMap current() const { return m_props; }
    static void registerTypes();

private slots:
    void schedule();
    void refresh();

private:
    void rewatch();
    std::function<void(const QVariantMap &)> m_update;
    QVariantMap m_props;
    QString m_rolesDir, m_devDir, m_mediaDir;
    QFileSystemWatcher m_watch;
    QTimer m_debounce;
    int m_mountsFd = -1;
    QSocketNotifier *m_mounts = nullptr;
};
