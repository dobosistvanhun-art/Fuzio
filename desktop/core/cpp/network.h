// Fusion Core — Network modul (0.0.95, C++; István döntése: a Core nyelve C++, a modulok sorrendje: Network az első
// új). A Wi-Fi-t az iwd kezeli (rendszerbusz, net.connman.iwd): a modul az iwd jelzéseiből frissül (ObjectManager
// InterfacesAdded / Removed, PropertiesChanged), a jelerősséget az iwd SignalLevelAgent-je adja (küszöbök:
// -60 / -67 / -74 / -82 dBm → 4…0 oszlop — ugyanaz, mint a fusion_net.level). A címek és a vezetékes csatolók a
// kernel rtnetlink-jelzéseire frissülnek. Lekérdező időzítő nincs (csak ha az iwd nem engedi az ügynököt: akkor
// 30 mp-enként a jelerősség, kapcsolódott állapotban).
#pragma once
#include <QDBusConnection>
#include <QDBusVirtualObject>
#include <QObject>
#include <QSocketNotifier>
#include <QTimer>
#include <QVariantMap>
#include <functional>

struct Link {
    QString name, state, ip;
    bool operator==(const Link &o) const { return name == o.name && state == o.state && ip == o.ip; }
};
Q_DECLARE_METATYPE(Link)
using LinkList = QList<Link>;
Q_DECLARE_METATYPE(LinkList)

class Network : public QDBusVirtualObject {
    Q_OBJECT
public:
    // update: a Core-nak átadott friss tulajdonságok (a változottakat a Core jelzi)
    explicit Network(std::function<void(const QVariantMap &)> update, QObject *parent = nullptr);
    QVariantMap current() const { return m_props; }
    static void registerTypes();

    // a jelerősség-ügynök (net.connman.iwd.SignalLevelAgent) a rendszerbuszon
    QString introspect(const QString &path) const override;
    bool handleMessage(const QDBusMessage &msg, const QDBusConnection &conn) override;

private slots:
    void scheduleReload();
    void reload();
    void onLinkEvent();
    void pollSignal();

private:
    void publish();
    void registerAgent();
    void refreshLinks();

    std::function<void(const QVariantMap &)> m_update;
    QDBusConnection m_sys;
    QVariantMap m_props;
    QString m_station;        // a Station objektum útja (pl. /net/connman/iwd/0/3)
    QString m_agentStation;   // ahol az ügynök regisztrálva van
    bool m_agentOk = false;
    int m_level = -1;
    QTimer m_debounce, m_linkDebounce, m_signalPoll;
    int m_rtnl = -1;
    QSocketNotifier *m_rtnlNotifier = nullptr;
};
