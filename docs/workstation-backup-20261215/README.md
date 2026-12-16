# Map Problem Tree recovery

Check out `backup/20261215-melissa` and run the following commands from the repository root with Python 3.9 or newer.

```sh
python -B -m unittest discover -s tests -t .
python -B -m mpt catalog count-spans --depth 2
python -B -m mpt catalog --json
```

The [project guide](../../README.md) covers the native graph export. See the
[session](SESSION.md), [strategy](STRATEGY.md), [exclusions](EXCLUDED.md)
and [review checklist](NEXT-STEPS.md) for this snapshot.
