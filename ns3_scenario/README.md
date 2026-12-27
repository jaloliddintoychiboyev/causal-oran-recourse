# ns3-oran two-xApp conflict scenario

Scenario source for the Paper 2 §5 ns3-oran experiment.

## Install (once)

From an Ubuntu / WSL shell:

```bash
sudo apt install -y g++ python3 python3-dev cmake ninja-build git pkg-config libsqlite3-dev libxml2-dev sqlite3
git clone --depth 1 --branch ns-3.42 https://gitlab.com/nsnam/ns-3-dev.git
cd ns-3-dev/contrib
git clone https://github.com/usnistgov/ns3-oran.git oran
cd ..
cp /path/to/this/oran-two-xapp-conflict.cc scratch/
./ns3 configure --enable-examples --enable-tests
./ns3 build oran-two-xapp-conflict
```

## Run the sweep

4 seeds × 2 CMM policies × 120 s simulated time:

```bash
for seed in 1 2 3 4; do
  for pol in noop single; do
    NS_GLOBAL_VALUE="RngRun=$seed" ./ns3 run \
      "oran-two-xapp-conflict --sim-time=120s --cmm-policy=$pol --db-file=oran-run-s${seed}-${pol}.db"
  done
done
```

Each run writes an `oran-run-s{seed}-{policy}.db` SQLite file. Copy them
into `data/ns3_runs/` and run `python scripts/analyze_ns3.py`.
