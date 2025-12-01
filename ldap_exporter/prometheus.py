
"""
This module provides a custom Prometheus collector for scraping metrics from an LDAP search.
The `LdapCollector` class is designed to integrate with the Prometheus Python client library
and expose LDAP metrics in a format that Prometheus can scrape. It supports dynamic metric
extension based on wildcard patterns and handles various data types, including integers, floats,
strings, booleans, and timestamps.
Key Features:
- Converts LDAP metrics with units (e.g., KB, MB, seconds) into standardized formats.
- Dynamically extends metrics based on wildcard patterns in the metric names.
- Handles various LDAP data types, including timestamps, durations, and numerical values.
- Provides Prometheus `GaugeMetricFamily` and `InfoMetricFamily` for exposing metrics.
Usage:
- Instantiate the `LdapCollector` with an LDAP client and a list of metrics to monitor.
- Register the collector with the Prometheus client library to expose metrics.
Dependencies:
- `prometheus_client`: Used for creating and exposing Prometheus metrics.
- `datetime`, `re`, `logging`: Used for data parsing, logging, and time handling.
"""
import re
import logging
from datetime import datetime, timedelta, timezone
from typing import Dict, Tuple, Union, Optional
from prometheus_client.core import GaugeMetricFamily, InfoMetricFamily
from prometheus_client.registry import Collector


# Create a logger for this module
logger = logging.getLogger(__name__)

class LdapCollector(Collector):
    """
    Custom Prometheus collector that scrapes metrics from an LDAP search.
    """


    def __init__(self, ldap_client, metrics=None):
        logger.debug("Initializing LdapCollector")
        self.ldap_client = ldap_client
        self.metrics = metrics
        self._extend_metrics(ldap_results=ldap_client.get_cached_results())

    def collect(self):
        logger.debug(f"Collecting {len(self.metrics)} metrics from LDAP")
        yield InfoMetricFamily(name='cnMonitor_collector',
                               documentation='Information about the cnMonitor LDAP Collector',
                               value={'status': 'running'})
        # # Example LDAP search (replace with actual implementation)
        ldap_results = self.ldap_client.get_cached_results()

        # # Example metric: total entries found
        total_entries = len(ldap_results)
        g_total = GaugeMetricFamily(name='cnMonitor_entries_total', documentation='Total cnMonitor entries found')
        g_total.add_metric([], total_entries)
        yield g_total

        # # Add more metrics as needed
        # # for every included metric, yield corresponding GaugeMetricFamily

        for metric in self.metrics:
            # #  err="unit \"KB\" not a suffix of metric \"cnMonitor_RecordManager_CacheStatistics_CurrentSize_EntryCacheSize\""
            found = ldap_results.get(metric, None)
            if found:
                if ("driverSet_Stats.drivers" in metric 
                    and "ProcessedOperationsCount" not in metric):
                    typed_entry_dict = self._typed_entries_from_entry_dict(entry_dict=found)
                    labels = sorted(typed_entry_dict.keys())
                    values = [typed_entry_dict[label][1] for label in labels]
                    i = InfoMetricFamily(name=f'cn{metric.replace(".", "_")}',
                                            documentation=f'cnMonitor info metric for {metric} - {key}',
                                            labels=labels
                                            )
                    i.add_metric(labels=values, value = {})
                    yield i
                    continue
                elif ("job_stats" in metric):
                    typed_entry_dict = self._typed_entries_from_entry_dict(entry_dict=found)
                    labels = sorted(typed_entry_dict.keys())
                    values = [typed_entry_dict[label][1] for label in labels]
                    i = InfoMetricFamily(name=f'cn{metric.replace(".", "_")}',
                                            documentation=f'cnMonitor info metric for {metric} - {key}',
                                            labels=labels
                                            )
                    i.add_metric(labels=values, value = {})
                    yield i
                    continue
                typed_entry_dict = self._typed_entries_from_entry_dict(entry_dict=found)
                for key, (val_type, val, *unit) in typed_entry_dict.items():
                    if val_type in ('int', 'float'):
                        suffix = f'{unit[0]}' if unit else 'total'
                        g = GaugeMetricFamily(name=f'cn{metric.replace(".", "_")}_{key}_{suffix}',
                                                documentation=f'cnMonitor gauge metric for {metric} - {key}',
                                                labels=[])
                        g.unit = unit[0] if unit else ''
                        g.add_metric(labels=[],
                                        value = float(val))
                        yield g
                    else:
                            i = InfoMetricFamily(name=f'cn{metric.replace(".", "_")}',
                                                    documentation=f'cnMonitor info metric for {metric} - {key}',
                                                    labels=[]
                                                    )
                            i.add_metric(labels=[key],
                                            value = {key: f"{val} {unit[0]}" if unit else f"{val}"})
                            yield i

    def _ground_metrics(self, number, unit) -> Tuple[Union[int, float], str]:
        """_summary_

        Args:
            number (_type_): the numeric value
            unit (_type_): the unit of the value

        Returns:
            Tuple[Union[int, float], str]: the converted value and its unit
        """
        if unit in ('Bytes', 'bytes'):
            return (number, 'bytes')
        if unit in ('KB', 'Kilobytes'):
            return (number * 1024, 'bytes')
        elif unit in ('MB', 'Megabytes'):
            return (number * 1024 * 1024, 'bytes')
        elif unit in ('GB', 'Gigabytes'):
            return (number * 1024 * 1024 * 1024, 'bytes')
        elif unit in ('TB', 'Terabytes'):
            return (number * 1024 * 1024 * 1024 * 1024, 'bytes')
        elif unit in ('s', 'Seconds'):
            return (number * 1000, 'ms')
        else:
            return (number, unit)

    def _extend_metrics(self, ldap_results):
        """
        For every wildcarded value in configuration 
        extend the metrics list with available metrics from LDAP result

        Args:
            ldap_results (_type_): The LDAP results to extend metrics with.
        """
        logger.debug("Extending metrics based on wildcard patterns")
        for metric in [item for item in self.metrics if item.endswith('.*')]:
            all_metrics = ldap_results.keys()
            extended_metrics = [
                m for m in all_metrics if m.startswith(metric[:-2])]
            # self.metrics.remove(metric)
            if extended_metrics:
                self.metrics.extend(extended_metrics)

    def _typed_entries_from_entry_dict(self, entry_dict) -> Dict[str, Tuple[str, Union[int, float, str, bool], Optional[str]]]:
        """_summary_

        Args:
            entry_dict (_type_Dictionary): The LDAP result entry as a dictionary.

        Returns:
            Dict[str, Tuple[str, Union[int, float, str, bool], Optional[str]]]: 
            A dictionary containing 
            - a type description (str),
            - the value (int, float, str, bool),
            - and an optional unit (str) 
            for each key in the entry_dict.
        """
        result = {}
        for key, val in entry_dict.items():
            try:
                if isinstance(val, str):
                    if key == 'eDirectoryAgentVersion':
                        result[key] = ('version', str(val))
                        continue
                    if key == 'eDirectoryUpTime':
                        result[key] = ('uptime', str(timedelta(seconds=int(val))))
                        continue
                    if key == 'nextScheduledRun':
                        result[key] = ('time', str(timedelta(seconds=int(val))))
                        continue
                    if key == 'EngineVersion':
                        result[key] = ('version', str(val))
                        continue
                    if key.endswith('DN'):
                        result[key] = ('dn', str(val))
                        continue
                    ## is float
                    elif re.match(r'^\d+\.\d+$', val):
                        result[key] = ('float', float(val))
                    ## is int
                    elif re.match(r'^\d+$', val):
                        if 'uptime' in key.lower() or 'downtime' in key.lower():
                            lbl = 'uptime' if 'uptime' in key.lower() else 'downtime'
                            result[key] = (lbl, str(timedelta(seconds=int(val))))
                        else:
                            result[key] = ('int', int(val))
                    ## number with unit
                    elif ((match := re.match(r'^([-+]?(?:\d+\.\d+|\d+))\s+(\w+)$', val))
                          and match.group(1).count('.') <= 1):
                        number, unit = self._ground_metrics(float(match.group(1)) if '.' in match.group(1) else int(match.group(1)), match.group(2))
                        if isinstance(number, float):
                            result[key] = ('float', float(number), unit)
                        elif isinstance(number, int):
                            result[key] = ('int', int(number), unit)
                        else:
                            result[key] = ('str', val)
                    ## is boolean
                    elif (math := re.match(r'^(true|false)$', val, re.IGNORECASE)):
                        result[key] = ('bool', True if math.group(1).lower() == 'true' else False)
                    
                    elif ("currtime" in key.lower() or "schedule" in key.lower()):
                        if re.match(r'^\d{14}Z$', val):
                            dt = datetime.strptime(val, '%Y%m%d%H%M%SZ')
                            result[f'{key}'] = ('time', dt.isoformat(), "UTC")
                        elif re.match(r'^\d+$', val):  # Check if it's a Unix timestamp
                            dt = datetime.fromtimestamp(int(val), timezone.utc)
                            result[f'{key}'] = ('time', dt.isoformat(), "UTC")
                    elif ("uptime" == key.lower() or "downtime" == key.lower()):
                        pattern = r'(?:(\d+)\s+days?)?\s*(?:(\d+)\s+hours?)?\s*(?:(\d+)\s+minutes?)?\s*(?:(\d+)\s+seconds?)?\s*(?:(\d+)\s+milliseconds?)?'
                        match = re.match(pattern, val)

                        result[key] = (key.lower(), str(timedelta(days=int(match.group(1) or 0),
                                                    hours=int(match.group(2) or 0),
                                                    minutes=int(match.group(3) or 0),
                                                    seconds=int(match.group(4) or 0),
                                                    milliseconds=int(match.group(5) or 0))))
                    else:
                        result[key] = ('str', val)
                else:
                    result[key] = (type(val).__name__, val)
            except Exception as e:
                result[key] = ('error', str(e))
        return result
