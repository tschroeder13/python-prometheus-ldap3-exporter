# python-prometheus-cn_monitor-exporter

A custom Prometheus LDAP exporter written in Python using ldap3. It is supposed to be an example solution for querying and caching a bunch of data from a single LDAP server and prepare that data for scraping.

This particular implementation is designed for a NetIQ eDirectory. Adaptation is needed for any other LDAP server and metrics.

## Inspiration

[Python Monitoring with Prometheus](https://betterstack.com/community/guides/monitoring/prometheus-python-metrics/)<br/>
[Creating a Python Prometheus Exporter with prometheus-client and Docker](https://blog-app.yahyamachat.com/blogs/create_python_prometheus_exporter)<br/>

## Architecture and Dependencies

This docker container will provide an exporter based on the official [Python client for Prometheus](https://github.com/prometheus/client_python).
It uses [ldap3](https://github.com/cannatag/ldap3) to query any given LDAP server.

Every  exporter

```mermaid
classDiagram
    namespace Prometheus {
        class CustomCollector {
            +collect()
            +describe()
        }
        class LdapCollector{
            +String ldap_host
            +int ldap_port
            +string ldap_cert
        }
    }
    namespace LDAP {
        class LdapMetricsCache{
            +Lock cache_lock
            +Dictionary cache
        }
    }
    CustomCollector <|-- LdapCollector


```

## Configuration
    


# CN=Monitor


```mermaid
flowchart LR
Monitor
Monitor --> Agent
Agent --> Partition
Agent --> Status
Agent --> BackGroundProcInterval
subgraph BackGroundProcInterval1
BackGroundProcInterval --> ArcResolveTimerThread["ARC resolve timer thread"]
BackGroundProcInterval --> BacklinkProc
BackGroundProcInterval --> CpuUsageMonitor["CPU Usage monitor"]
BackGroundProcInterval --> CheckBacklinks
BackGroundProcInterval --> CheckExtRefProc
BackGroundProcInterval --> ExtRefRefreshProc
BackGroundProcInterval --> Janitor
BackGroundProcInterval --> RunLimberUp
BackGroundProcInterval --> Limber
BackGroundProcInterval --> HiConvergenceHeartBeat
BackGroundProcInterval --> ObitProc
BackGroundProcInterval --> PartitionPurgeProcess
BackGroundProcInterval --> PredicateStatisticsUpdate["Predicate Statistics Update"]
BackGroundProcInterval --> RNRAdvertise
BackGroundProcInterval --> RefreshBinderyContext
BackGroundProcInterval --> RepairInactiveReplicas["Repair Inactive Replicas"]
BackGroundProcInterval --> SchemaProc
BackGroundProcInterval --> SkulkerProc
BackGroundProcInterval --> SkulkerWorkerProc
end
Monitor --> DHOST
Monitor --> DHOST --> InBoundConnection
Monitor --> DHOST --> ThreadPool
Monitor --> Dclient
Monitor --> Dclient --> OutBoundConnection
Monitor --> Dclient --> OutBoundContext
Monitor --> LDAP
Monitor --> LDAP --> LDAPStatistics
Monitor --> LDAP --> LDAPStatistics --> Bindings
Monitor --> LDAP --> LDAPStatistics --> Errors
Monitor --> LDAP --> LDAPStatistics --> IncomingOperations
Monitor --> LDAP --> LDAPStatistics --> OutgoingOperations
Monitor --> LDAP --> LDAPStatistics --> Replications
Monitor --> LDAP --> LDAPStatistics --> TrafficVolume
Monitor --> RecordManager
Monitor --> RecordManager --> Size
Monitor --> RecordManager --> CheckPointThreadData
Monitor --> RecordManager --> CacheStatistics
Monitor --> RecordManager --> CacheStatistics --> CacheFaultLooks
Monitor --> RecordManager --> CacheStatistics --> CacheFaults
Monitor --> RecordManager --> CacheStatistics --> HitLooks
Monitor --> RecordManager --> CacheStatistics --> Hits
Monitor --> RecordManager --> CacheStatistics --> ItemsCached
Monitor --> RecordManager --> CacheStatistics --> OldVersionCachedCount
Monitor --> RecordManager --> CacheStatistics --> MaximumSize
Monitor --> RecordManager --> CacheStatistics --> CurrentSize
Monitor --> RecordManager --> CacheStatistics --> OldVersionCachedSize
```


# Prometheus QL snippets

## DriverSet_Stats only
```regex
{__name__=~"^cnMonitor_IDM_driverSet_Stats_(?:info|numberOfDrivers__total|running__total|starting__total|disabled_count__total|stopped__total|startUpOption_manual_count__total|startUpOption_disabled_count__total|startUpOption_auto-start_count__total)"}
```