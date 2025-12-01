import json
import os

class MockLdapClient:
    def __init__(self, filepath):
        self.filepath = filepath
        self.load_mock_data()

    def load_mock_data(self):
        # Load mock data from the specified file
        with open(self.filepath, 'r', encoding='utf-8') as f:
            self.mock_data = json.load(f)

    def get_cached_results(self):
        # Return mock LDAP results for testing purposes
        
        return self.mock_data
    
    