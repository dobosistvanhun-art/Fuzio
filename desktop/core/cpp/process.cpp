#include "process.h"

#include <QDBusConnection>
#include <QDBusMetaType>
#include <QDateTime>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <sys/stat.h>
#include <unistd.h>

QDBusArgument &operator<<(QDBusArgument &a, const Proc &p) {
    a.beginStructure();
    a << p.pid << p.ppid << p.uid << p.name << p.state << p.cpu << p.rss;
    a.endStructure();
    return a;
}
const QDBusArgument &operator>>(const QDBusArgument &a, Proc &p) {
    a.beginStructure();
    a >> p.pid >> p.ppid >> p.uid >> p.name >> p.state >> p.cpu >> p.rss;
    a.endStructure();
    return a;
}

void Process::registerTypes() {
    qDBusRegisterMetaType<Proc>();
    qDBusRegisterMetaType<ProcList>();
}

static QByteArray readAll(const QString &path) {
    QFile f(path);
    if (!f.open(QIODevice::ReadOnly)) return {};
    return f.readAll();
}

Process::Process(std::function<void(const QVariantMap &)> update, const QDBusConnection &bus, QObject *parent)
    : QObject(parent), m_update(std::move(update)),
      m_watch(QString(), bus, QDBusServiceWatcher::WatchForUnregistration) {
    m_proc = qEnvironmentVariableIsSet("FUSION_CORE_PROC") ? qEnvironmentVariable("FUSION_CORE_PROC") : QStringLiteral("/proc");
    m_timer.setInterval(qEnvironmentVariableIntValue("FUSION_CORE_PROCESS_MS") > 0
                            ? qEnvironmentVariableIntValue("FUSION_CORE_PROCESS_MS") : 3000);
    connect(&m_timer, &QTimer::timeout, this, &Process::sample);
    // a feliratkozó kilépett / lebontotta a kapcsolatát → leiratkozás (nem mér tovább senkinek)
    connect(&m_watch, &QDBusServiceWatcher::serviceUnregistered, this, &Process::unsubscribe);
    sample();
}

void Process::subscribe(const QString &sender) {
    if (sender.isEmpty() || m_subs.contains(sender)) return;
    m_subs.insert(sender);
    m_watch.addWatchedService(sender);
    if (!m_timer.isActive()) m_timer.start();
    sample();                                      // azonnal friss értékek (és a Subscribers)
}

void Process::unsubscribe(const QString &sender) {
    if (!m_subs.remove(sender)) return;
    m_watch.removeWatchedService(sender);
    if (m_subs.isEmpty()) m_timer.stop();
    m_props["Subscribers"] = uint(m_subs.size());
    m_update(m_props);
}

void Process::sample() {
    // processzor: a /proc/stat első sora (user nice system idle iowait irq softirq steal), különbség az előzőhöz
    const QList<QByteArray> cpu = readAll(m_proc + "/stat").split('\n').value(0).simplified().split(' ');
    qulonglong total = 0, idle = 0;
    for (int i = 1; i < cpu.size() && i <= 8; ++i) total += cpu[i].toULongLong();
    idle = cpu.value(4).toULongLong() + cpu.value(5).toULongLong();
    int cpuPct = 0;
    if (m_prevTotal && total > m_prevTotal)
        cpuPct = qBound(0, int(100.0 * double((total - m_prevTotal) - (idle - m_prevIdle)) / double(total - m_prevTotal) + 0.5), 100);
    m_prevTotal = total;
    m_prevIdle = idle;
    QHash<QByteArray, qulonglong> mem;
    for (const QByteArray &l : readAll(m_proc + "/meminfo").split('\n')) {
        const int c = l.indexOf(':');
        if (c > 0) mem.insert(l.left(c), l.mid(c + 1).simplified().split(' ').value(0).toULongLong() * 1024);
    }
    const auto mib = [](qulonglong b) { return b / 1048576 * 1048576; };   // MiB-re kerekítve: kevesebb fölösleges jelzés
    const double load = readAll(m_proc + "/loadavg").split(' ').value(0).toDouble();
    uint count = 0;
    for (const QString &d : QDir(m_proc).entryList(QDir::Dirs | QDir::NoDotAndDotDot))
        if (!d.isEmpty() && d[0].isDigit()) ++count;
    m_props = {{"CpuPercent", cpuPct},
               {"Load1", qRound(load * 100) / 100.0},
               {"MemTotal", mib(mem.value("MemTotal"))},
               {"MemUsed", mib(mem.value("MemTotal") - qMin(mem.value("MemTotal"), mem.value("MemAvailable")))},
               {"SwapTotal", mib(mem.value("SwapTotal"))},
               {"SwapUsed", mib(mem.value("SwapTotal") - qMin(mem.value("SwapTotal"), mem.value("SwapFree")))},
               {"ProcessCount", count},
               {"Subscribers", uint(m_subs.size())}};
    m_update(m_props);
}

ProcList Process::processes() {
    static const long clk = sysconf(_SC_CLK_TCK) > 0 ? sysconf(_SC_CLK_TCK) : 100;
    static const long page = sysconf(_SC_PAGESIZE) > 0 ? sysconf(_SC_PAGESIZE) : 4096;
    const qint64 now = QDateTime::currentMSecsSinceEpoch();
    const double dt = m_prevProcMs ? qMax<double>(0.001, (now - m_prevProcMs) / 1000.0) : 0;
    QHash<uint, qulonglong> ticks;
    ProcList out;
    for (const QString &d : QDir(m_proc).entryList(QDir::Dirs | QDir::NoDotAndDotDot)) {
        bool ok = false;
        const uint pid = d.toUInt(&ok);
        if (!ok) continue;
        const QByteArray s = readAll(m_proc + "/" + d + "/stat");
        const int lp = s.indexOf('('), rp = s.lastIndexOf(')');
        if (lp < 0 || rp < lp) continue;
        const QList<QByteArray> r = s.mid(rp + 2).split(' ');
        if (r.size() < 22) continue;
        Proc p;
        p.pid = pid;
        p.name = QString::fromUtf8(s.mid(lp + 1, rp - lp - 1));
        p.state = QString::fromLatin1(r[0]);
        p.ppid = r[1].toUInt();
        p.rss = r[21].toULongLong() * qulonglong(page);
        struct stat st {};
        if (::stat(QFile::encodeName(m_proc + "/" + d).constData(), &st) == 0) p.uid = st.st_uid;
        const qulonglong t = r[11].toULongLong() + r[12].toULongLong();
        ticks.insert(pid, t);
        if (dt > 0 && m_prevTicks.contains(pid) && t >= m_prevTicks.value(pid))
            p.cpu = qRound(1000.0 * double(t - m_prevTicks.value(pid)) / double(clk) / dt) / 10.0;
        out.append(p);
    }
    m_prevTicks = ticks;
    m_prevProcMs = now;
    return out;
}
