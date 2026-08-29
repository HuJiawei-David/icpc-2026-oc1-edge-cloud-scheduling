# gates_v15.md — G1/G2 physics-gate tables (measured on the shipped artifact 2251A_v15s.cpp)

Doubles as the calibration key for reading the official 22-line feedback (handoff §8).

## G1 — conveyor physics (6 classes x N in {32,256,2000}; all-arrive-t0 fixed pools)
realized = interactor-measured mid-80% token rate; ceil = the solution's own oracle-verified
f(N) rate at the grid point, conditioned on an r%K cloud spread. Gate: realized/ceil >= 0.9.
latbound N<=256 exceeds its spread-conditioned ceiling because the live AM4 cloud index
concentrates assignments on latency-bound physics (fewer lat payments per beat).

```
config                  N |  realized      ceil   v14rate | r/ceil  r/v14 | op
cbound               2000 |   28.7509   28.0899   24.1258 |   1.02   1.19 | m=2 W=2 mu=0 (grid 2048)
cbound                256 |   11.4827   11.5522    9.4294 |   0.99   1.22 | m=1 W=2 mu=0 (grid 256)
cbound                 32 |    2.0246    2.0404    1.6447 |   0.99   1.23 | m=1 W=2 mu=0 (grid 32)
ebound               2000 |   20.9379   20.5228   19.7281 |   1.02   1.06 | m=1 W=2 mu=0 (grid 2048)
ebound                256 |   10.1307   10.1921    8.2567 |   0.99   1.23 | m=1 W=2 mu=0 (grid 256)
ebound                 32 |    1.9674    1.9828    1.4562 |   0.99   1.35 | m=1 W=2 mu=0 (grid 32)
flat                 2000 |   83.0409   82.2910   70.6429 |   1.01   1.18 | m=2 W=3 mu=0 (grid 2048)
flat                  256 |   11.4900   11.5335   10.4212 |   1.00   1.10 | m=2 W=3 mu=0 (grid 256)
flat                   32 |    1.4519    1.4632    1.3305 |   0.99   1.09 | m=1 W=3 mu=0 (grid 32)
knee                 2000 |   15.9999   16.1204    5.6225 |   0.99   2.85 | m=16 W=4 mu=0 (grid 2048)
knee                  256 |   11.7235   11.6940    5.0397 |   1.00   2.33 | m=2 W=4 mu=0 (grid 256)
knee                   32 |    1.7321    1.7390    1.6546 |   1.00   1.05 | m=2 W=3 mu=0 (grid 32)
latbound             2000 |   12.5182   12.6971   12.4792 |   0.99   1.00 | m=1 W=1 mu=1 (grid 2048)
latbound              256 |    2.5599    1.6046    1.5749 |   1.60   1.63 | m=1 W=1 mu=1 (grid 256)
latbound               32 |    0.7279    0.2000    0.1875 |   3.64   3.88 | m=1 W=1 mu=1 (grid 32)
wirebound            2000 |    0.2496    0.2487    0.2497 |   1.00   1.00 | m=3 W=1 mu=1 (grid 2048)
wirebound             256 |    0.2485    0.2542    0.2495 |   0.98   1.00 | m=3 W=3 mu=0 (grid 256)
wirebound              32 |    0.2462    0.2462    0.2460 |   1.00   1.00 | m=1 W=1 mu=1 (grid 32)
FAILS: none
```

## G2 — burst-overload prefill (official SLO semantics; F8 machinery live)
best-planned = best mean tdr over a 12-posture EPLAN sweep. Gate: default within 10%.
Measured finding: theta's tdr lever is inert under prefill-first resource ordering; the
L_out=1 'strictly better tdr' criterion's premise was falsified by the oracle (see log P2).

```
g2_cb    v15 tdr=   4096.4 score= 789.11 | v14 tdr=   4098.7 score= 789.50 | best-planned tdr=   4096.4 | tdr/best=1.000 
g2_eb    v15 tdr=   5072.8 score= 721.60 | v14 tdr=   5072.8 score= 721.66 | best-planned tdr=   5072.8 | tdr/best=1.000 
g2_l1    v15 tdr=   5589.0 score= 648.27 | v14 tdr=   5589.0 score= 648.27 | best-planned tdr=   5588.9 | tdr/best=1.000 
g2_l1b   v15 tdr=   2795.9 score= 619.52 | v14 tdr=   2795.9 score= 619.52 | best-planned tdr=   2796.1 | tdr/best=1.000 
g2_lat   v15 tdr=   5181.5 score= 962.73 | v14 tdr=   5181.5 score= 962.73 | best-planned tdr=   5330.5 | tdr/best=0.972 
g2_mix   v15 tdr=   1500.3 score= 669.72 | v14 tdr=   1500.3 score= 669.72 | best-planned tdr=   1499.3 | tdr/best=1.001 
g2_up    v15 tdr=  51279.0 score= 541.33 | v14 tdr=  51279.0 score= 541.32 | best-planned tdr=  51279.0 | tdr/best=1.000 
FAILS: none
```
