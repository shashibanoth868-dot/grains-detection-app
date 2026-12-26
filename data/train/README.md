# Training data

Put labelled grain photos here, one subfolder per class:

```
data/train/
├── rice/    *.jpg
├── wheat/   *.jpg
├── maize/   *.jpg
└── millet/  *.jpg
```

Then run: `python main.py train --data data/train`

No real dataset is included in this repo — the `--demo` mode generates
synthetic sample images instead.
