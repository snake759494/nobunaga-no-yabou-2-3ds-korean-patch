python scripts/weak.py
python scripts/rp.py a w1 a w1 a w2 l w1 x w2 t:180,204 w2 a w2 t:280,90 w2 t:30,105 w2 t:210,56 w2 t:212,113 w2 a w2 a w3 b w1 b w1 x w1 a w8 $(for i in $(seq 85); do echo b w0.9; done)
python scripts/weak.py; python scripts/rp.py w3 b w1 b w1 b w1 x w1 a w10 w5 s:a0
