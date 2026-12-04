"""Run the Dag's Dash tests from the command line.

    python3 run_tests.py            all tests, headless (no window, no sound)
    python3 run_tests.py -k boss    only tests whose names contain "boss"

Uses the standard library's unittest; saves and settings go to a throwaway folder.
"""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))


def main(argv):
    os.environ['SDL_VIDEODRIVER'] = 'dummy'
    os.environ['SDL_AUDIODRIVER'] = 'dummy'
    os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'
    os.environ['DAGSDASH_DATA'] = tempfile.mkdtemp(prefix='dagsdash-tests-')
    sys.path.insert(0, HERE)
    loader = unittest.TestLoader()
    if '-k' in argv:
        loader.testNamePatterns = ['*' + argv[argv.index('-k') + 1] + '*']
    suite = loader.discover(os.path.join(HERE, 'tests'), top_level_dir=HERE)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
