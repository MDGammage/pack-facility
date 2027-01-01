import os
import subprocess
import sys
import unittest

PYTHON = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "python")

# imports every module of the pack in a clean interpreter and prints what else came with them
LOADED = """
import sys
sys.path.insert(0, sys.argv[1])
before = set(sys.modules)
import facility_pack.check_fit, facility_pack.check_layout, facility_pack.layout, facility_pack.register
import facility_pack.check_register, facility_pack.measure_list, facility_pack.zones
loaded = {name.split(".")[0] for name in set(sys.modules) - before}
print(sorted(loaded - set(sys.stdlib_module_names) - {"facility_pack"}))
"""


class Package(unittest.TestCase):
    def test_the_package_imports(self):
        import facility_pack

        self.assertEqual(facility_pack.__name__, "facility_pack")

    def test_the_modules_load_only_the_standard_library(self):
        out = subprocess.run([sys.executable, "-I", "-S", "-c", LOADED, PYTHON], capture_output=True, text=True,
                             check=True)
        self.assertEqual(out.stdout.strip(), "[]")
