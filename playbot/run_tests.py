"""Run the bot's own tests: python3 playbot/run_tests.py [-k word]. They need pygame."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main(argv):
    sys.path.insert(0, ROOT)
    loader = unittest.TestLoader()
    if '-k' in argv:
        loader.testNamePatterns = ['*' + argv[argv.index('-k') + 1] + '*']
    suite = loader.discover(os.path.join(ROOT, 'playbot', 'tests'), top_level_dir=ROOT)
    return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
