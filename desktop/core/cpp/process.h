// Fusion Core — Process modul (0.0.101, C++; a jóváhagyott sorrend utolsó modulja). A rendszer terhelése
// (valódi processzor-% a /proc/stat különbségéből, memória, swap, átlagterhelés, folyamatok száma) és a folyamatlista.
// A /proc-nak nincs változásjelzése (a folyamat-értesítő netlinkhez root kellene), ezért itt mérés van — de csak
// akkor, ha valaki kéri: a Subscribe() hívó(k) amíg a buszon vannak, 3 mp-enként; feliratkozó nélkül nincs időzítő.
// A folyamatlistát a Processes() adja hívásra (a processzor-% az előző hívás óta).
#pragma once
#include <QDBusArgument>
#include <QDBusServiceWatcher>
#include <QHash>
#include <QObject>
#include <QSet>
#include <QTimer>
#include <QVariantMap>
#include <functional>

struct Proc {
    uint pid = 0, ppid = 0, uid = 0;
    QString name, state;
    double cpu = 0;
    qulonglong rss = 0;
};
Q_DECLARE_METATYPE(Proc)
using ProcList = QList<Proc>;
Q_DECLARE_METATYPE(ProcList)

class Process : public QObject {
    Q_OBJECT
public:
    Process(std::function<void(const QVariantMap &)> update, const QDBusConnection &bus, QObject *parent = nullptr);
    QVariantMap current() const { return m_props; }
    static void registerTypes();
    void subscribe(const QString &sender);
    void unsubscribe(const QString &sender);
    ProcList processes();
    int subscribers() const { return m_subs.size(); }
public slots:
    void sample();

private:
    std::function<void(const QVariantMap &)> m_update;
    QVariantMap m_props;
    QString m_proc;
    QTimer m_timer;
    QDBusServiceWatcher m_watch;
    QSet<QString> m_subs;
    qulonglong m_prevTotal = 0, m_prevIdle = 0;
    QHash<uint, qulonglong> m_prevTicks;
    qint64 m_prevProcMs = 0;
};
