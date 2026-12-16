#include "fusioncore.h"

#include <QDBusArgument>
#include <QDBusConnection>
#include <QDBusInterface>
#include <QDBusMessage>
#include <QDBusPendingCallWatcher>
#include <QDBusPendingReply>
#include <QDBusVariant>

static const QString SERVICE = QStringLiteral("org.fusionos.Core");
static const QString IF_PROPS = QStringLiteral("org.freedesktop.DBus.Properties");

// összetett D-Bus-érték (QDBusArgument) → egyszerű QML-érték; az a(ssd) (hőmérők) → [{chip, label, c}].
// A QDBusArgument egyszer olvasható, ezért beérkezéskor alakítjuk át.
static QVariant plain(const QVariant &v) {
    if (!v.canConvert<QDBusArgument>()) return v;
    const QDBusArgument a = v.value<QDBusArgument>();
    if (a.currentSignature() != QLatin1String("a(ssd)")) return v;
    QVariantList out;
    a.beginArray();
    while (!a.atEnd()) {
        QString chip, label;
        double c = 0;
        a.beginStructure();
        a >> chip >> label >> c;
        a.endStructure();
        out.append(QVariantMap{{"chip", chip}, {"label", label}, {"c", c}});
    }
    a.endArray();
    return out;
}

CoreClient::CoreClient(const QString &path, const QString &iface, QObject *parent)
    : QObject(parent), m_path(path), m_iface(iface) {
    QDBusConnection bus = QDBusConnection::sessionBus();
    bus.connect(SERVICE, m_path, IF_PROPS, "PropertiesChanged", this,
                SLOT(onPropertiesChanged(QString, QVariantMap, QStringList)));
    m_watcher = new QDBusServiceWatcher(SERVICE, bus, QDBusServiceWatcher::WatchForOwnerChange, this);
    connect(m_watcher, &QDBusServiceWatcher::serviceOwnerChanged, this, [this](const QString &, const QString &, const QString &now) {
        if (now.isEmpty()) {
            m_available = false;
            emit availableChanged();
        } else {
            reload();
        }
    });
    reload();
}

void CoreClient::reload() {
    // aszinkron GetAll (az első hívás D-Bus-aktiválással el is indítja a szolgáltatást)
    QDBusMessage m = QDBusMessage::createMethodCall(SERVICE, m_path, IF_PROPS, "GetAll");
    m << m_iface;
    auto *w = new QDBusPendingCallWatcher(QDBusConnection::sessionBus().asyncCall(m, 10000), this);
    connect(w, &QDBusPendingCallWatcher::finished, this, [this](QDBusPendingCallWatcher *w) {
        QDBusPendingReply<QVariantMap> r = *w;
        w->deleteLater();
        if (r.isError()) {
            if (m_available) { m_available = false; emit availableChanged(); }
            return;
        }
        m_props.clear();
        const QVariantMap all = r.value();
        for (auto it = all.cbegin(); it != all.cend(); ++it) m_props.insert(it.key(), plain(it.value()));
        m_available = true;
        emit availableChanged();
        emit changed();
    });
}

void CoreClient::onPropertiesChanged(const QString &iface, const QVariantMap &changed, const QStringList &) {
    if (iface != m_iface) return;
    for (auto it = changed.cbegin(); it != changed.cend(); ++it) m_props.insert(it.key(), plain(it.value()));
    emit this->changed();
}

Power::Power(QObject *parent) : CoreClient("/org/fusionos/Core/Power", "org.fusionos.Core.Power", parent) {}

void Power::refresh() {
    QDBusConnection::sessionBus().asyncCall(
        QDBusMessage::createMethodCall(SERVICE, "/org/fusionos/Core/Power", "org.fusionos.Core.Power", "Refresh"));
}

Hardware::Hardware(QObject *parent) : CoreClient("/org/fusionos/Core/Hardware", "org.fusionos.Core.Hardware", parent) {
    // melyik megvalósítás fut (python / cpp) — aszinkron, a szolgáltatás minden (újra)megjelenésekor
    connect(this, &CoreClient::availableChanged, this, [this]() {
        if (!available()) return;
        QDBusMessage m = QDBusMessage::createMethodCall(SERVICE, "/org/fusionos/Core", IF_PROPS, "Get");
        m << QStringLiteral("org.fusionos.Core") << QStringLiteral("Implementation");
        auto *w = new QDBusPendingCallWatcher(QDBusConnection::sessionBus().asyncCall(m, 5000), this);
        connect(w, &QDBusPendingCallWatcher::finished, this, [this](QDBusPendingCallWatcher *w) {
            QDBusPendingReply<QDBusVariant> r = *w;
            w->deleteLater();
            if (r.isError()) return;
            m_impl = r.value().variant().toString();
            emit implementationChanged();
        });
    });
}

QVariantList Hardware::temperatures() const { return prop("Temperatures", QVariantList()).toList(); }
