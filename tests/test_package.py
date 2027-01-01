import unittest


class Package(unittest.TestCase):
    def test_the_package_imports(self):
        import facility_pack

        self.assertEqual(facility_pack.__name__, "facility_pack")
