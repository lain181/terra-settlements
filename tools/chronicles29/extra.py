"""Audit additional sites without requiring a previous plan on the same terrain."""
from verify import audit,route,Path,sys
def main():
    for folder in map(Path,sys.argv[1:]):
        for file in sorted(folder.glob('*.tsv')):
            assert audit(file,Path('/dev/null'))
            route(file)
if __name__=='__main__':main()
