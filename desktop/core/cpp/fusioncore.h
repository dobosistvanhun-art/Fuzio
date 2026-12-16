// Fusion.Core QML-modul (0.0.93): a Fusion Core szolgáltatás (fusiond, bármelyik megvalósítás) tulajdonságai QML-ben.
//
//     import Fusion.Core
//     Text { text: Power.available ? Power.percent + " %" : "—" }      // Power.onAc, Power.state, Hardware.cpuTemp …
//
// A tulajdonságok a D-Bus PropertiesChanged jelzésére frissülnek (nincs lekérdező időzítő a felületben); ha a
// szolgáltatás újraindul, a modul újra beolvas mindent (QDBusServiceWatcher). Az első használat D-Bus-aktiválással
// el is indítja a szolgáltatást.
#pragma once
#include <QDBusServiceWatcher>
#include <QObject>
#include <QVariantList>
#include <QVariantMap>
#include <QtQml/qqmlregistration.h>

class CoreClient : public QObject {
    Q_OBJECT
public:
    CoreClient(const QString &path, const QString &iface, QObject *parent = nullptr);
    bool available() const { return m_available; }
    QVariant prop(const QString &name, const QVariant &def) const { return m_props.value(name, def); }
signals:
    void changed();
    void availableChanged();
private slots:
    void onPropertiesChanged(const QString &iface, const QVariantMap &changed, const QStringList &invalidated);
    void reload();
private:
    QString m_path, m_iface;
    QVariantMap m_props;
    bool m_available = false;
    QDBusServiceWatcher *m_watcher;
};

class Power : public CoreClient {
    Q_OBJECT
    QML_ELEMENT
    QML_SINGLETON
    Q_PROPERTY(bool available READ available NOTIFY availableChanged)
    Q_PROPERTY(bool hasBattery READ hasBattery NOTIFY changed)
    Q_PROPERTY(bool onAc READ onAc NOTIFY changed)
    Q_PROPERTY(int percent READ percent NOTIFY changed)
    Q_PROPERTY(QString state READ state NOTIFY changed)
    Q_PROPERTY(int minutes READ minutes NOTIFY changed)
    Q_PROPERTY(int health READ health NOTIFY changed)
    Q_PROPERTY(QString summary READ summary NOTIFY changed)
public:
    explicit Power(QObject *parent = nullptr);
    bool hasBattery() const { return prop("HasBattery", false).toBool(); }
    bool onAc() const { return prop("OnAc", false).toBool(); }
    int percent() const { return prop("Percent", -1).toInt(); }
    QString state() const { return prop("State", "none").toString(); }
    int minutes() const { return prop("Minutes", -1).toInt(); }
    int health() const { return prop("Health", -1).toInt(); }
    QString summary() const { return prop("Summary", "").toString(); }
    Q_INVOKABLE void refresh();
};

class Hardware : public CoreClient {
    Q_OBJECT
    QML_ELEMENT
    QML_SINGLETON
    Q_PROPERTY(bool available READ available NOTIFY availableChanged)
    Q_PROPERTY(int cpuTemp READ cpuTemp NOTIFY changed)
    Q_PROPERTY(int gpuTemp READ gpuTemp NOTIFY changed)
    Q_PROPERTY(QVariantList temperatures READ temperatures NOTIFY changed)
    Q_PROPERTY(QString implementation READ implementation NOTIFY implementationChanged)
public:
    explicit Hardware(QObject *parent = nullptr);
    int cpuTemp() const { return prop("CpuTemp", -1).toInt(); }
    int gpuTemp() const { return prop("GpuTemp", -1).toInt(); }
    QVariantList temperatures() const;
    QString implementation() const { return m_impl; }
signals:
    void implementationChanged();
private:
    QString m_impl;
};
