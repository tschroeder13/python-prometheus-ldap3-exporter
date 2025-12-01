import json
import logging
import logging.config
import logging.handlers
import os
import sys

import yaml
from prometheus_client import REGISTRY, start_http_server

from ldap_exporter.ldap import LdapClient
from ldap_exporter.ldap_mock import MockLdapClient
from ldap_exporter.prometheus import LdapCollector

APP_NAME = "ldap_exporter"
CONFIG = r'./etc/ldap_exporter.yml'
logger = logging.getLogger(APP_NAME)
logging.log(logging.DEBUG, "Application Logger created for %s", APP_NAME)

def run_ldap_exporter(ldap_client: LdapClient, prometheus_config: dict):
    ldap_collector = LdapCollector(ldap_client, metrics=prometheus_config["include_metrics"])
    REGISTRY.register(ldap_collector)
    start_http_server(int(prometheus_config.get('port', 9100)), addr=prometheus_config.get('address', '127.0.0.1'))
    logger.info(f"Started LDAP Prometheus exporter on {prometheus_config.get('address', '127.0.0.1')}:{prometheus_config.get('port', 9100)}")
    logger.debug("Registered LdapCollector with Prometheus REGISTRY")

def run_mock_ldap_client(mock_config: dict):
    logger.debug("Initialized LdapClient (Mockup)")
    return MockLdapClient(filepath=os.path.abspath(mock_config.get('file', './ldap_results.json')))

def init_ldap_client(ldap_config: dict):
    logger.debug("Initialized LdapClient")
    return LdapClient(host=ldap_config['host'],
                            port=ldap_config['port'],
                            user=ldap_config['bind_dn'],
                            password=ldap_config['bind_pw'],
                            ca_cert=ldap_config['ca_cert'])
    
def write_mock_data(ldap_config: dict, mock_config: dict):
    ldap_client = init_ldap_client(ldap_config)
    result = ldap_client.get_cached_results()  # Initial cache population
    with open('ldap_results.json', 'w', encoding='utf-8') as f:
        f.write(json.dumps(result, indent=4, ensure_ascii=False))
    logger.debug("LDAP results have been written to ldap_results.json")


def main(config_file):
    config_path = os.path.abspath(config_file)
    with open(config_path, 'r') as file:
        config = yaml.safe_load(file)
    logging.config.dictConfig(config.get('logging', {}))
    logger.debug(f"Loaded configuration: {config_path}")
    
    if config.get('ldap', {}).get('enabled', False) and config.get('mockup', {}).get('enabled', False):
        logger.error("Both LDAP and Mockup modes are enabled. Please enable only one mode at a time.")
        sys.exit(1)
    if (config.get('ldap').get('enabled') 
        and not config.get('mockup').get('enabled')
        and not config.get('prometheus').get('enabled')):
        logger.error("Both LDAP and Prometheus modes are enabled. Please enable only one mode at a time.")
        sys.exit(1)

    if config.get('mockup', {}).get('enabled', False):
        mock_config = config['mockup']
        if mock_config.get('mode', 'write') == 'write':
            write_mock_data(ldap_config=config['ldap'], mock_config=mock_config)
            logger.info("Mockup mode: wrote LDAP results to file")
            sys.exit(0)
        else:
            ldap_client = run_mock_ldap_client(mock_config=config['mockup'])
            run_ldap_exporter(ldap_client=ldap_client, prometheus_config=config['prometheus'])
            logger.info("Running in mockup mode with MockLdapClient")
    elif config.get('ldap', {}).get('enabled', False) and config.get('prometheus', {}).get('enabled', False):
        ldap_client = init_ldap_client(config['ldap'])
        run_ldap_exporter(ldap_client=ldap_client, prometheus_config=config['prometheus'])
        logger.info("Running LDAP Prometheus Exporter")
    
    
    # Keep the main thread alive to allow background threads to run
    import time
    while True:
        time.sleep(1)

if __name__ == '__main__':
    main(CONFIG)
