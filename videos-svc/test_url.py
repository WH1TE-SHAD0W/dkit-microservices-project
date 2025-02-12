import unittest
import requests

class TestFlaskGetRoutes(unittest.TestCase):
    def setUp(self):
        self.base_url = 'http://auth:5000'  # Update the port if necessary
        self.routes = [
            '/',
            '/videos',
            '/search',
        ]

    def test_get_routes(self):
        for route in self.routes:
            with self.subTest(route=route):
                response = requests.get(f'{self.base_url}{route}')
                self.assertIn(response.status_code, [200, 302], f"GET {route} returned status code {response.status_code}")

if __name__ == '__main__':
    unittest.main()