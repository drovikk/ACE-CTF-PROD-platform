import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('validate_env', Path(__file__).parents[1] / 'scripts/validate_env.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class DeploymentConfigTests(unittest.TestCase):
    def setUp(self):
        self.env = {key: 'local-test-value-at-least-thirty-two-characters' for key in (
            'SECRET_KEY', 'MYSQL_ROOT_PASSWORD', 'MYSQL_PASSWORD', 'JWT_SECRET',
            'WEBHOOK_SECRET', 'REGISTRATION_SITE_URL', 'REGISTRATION_SITE_ADMIN_EMAIL',
            'REGISTRATION_SITE_ADMIN_PASSWORD', 'CTFD_ADMIN_EMAIL', 'CTFD_ADMIN_PASSWORD',
            'FRONTEND_URL', 'CTFD_PUBLIC_URL',
        )}
        self.env.update(EVENT_START_TIME='2027-01-15T13:00:00Z',
                        EVENT_END_TIME='2027-01-15T16:00:00Z',
                        RESULTS_RELEASE_TIME='2027-01-15T17:00:00Z')

    def test_valid_config(self):
        module.validate_env(self.env)

    def test_missing_and_placeholder_values(self):
        for value in ('', 'CHANGEME_WEBSITE_JWT_SECRET'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                module.validate_env({**self.env, 'JWT_SECRET': value})

    def test_short_shared_secret(self):
        with self.assertRaises(ValueError):
            module.validate_env({**self.env, 'WEBHOOK_SECRET': 'short'})

    def test_reversed_dates_and_missing_timezone(self):
        for value in ('2027-01-15T12:00:00Z', '2027-01-15T16:00:00'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                module.validate_env({**self.env, 'EVENT_END_TIME': value})


if __name__ == '__main__':
    unittest.main()
