"""The referee: everything a validator does to turn submitted models into weights.

- ``guard``:    static ONNX checks (operator whitelist, static shapes, size cap) and exact MAC counting.
- ``evaluate``: run a model on a batch and compare it with the reference via an exact McNemar test.
- ``scoring``:  copy defence, champions per slot, the tail pool, burn, and the final weight vector.
- ``epoch``:    one complete validator epoch (resolve commitments, sample data, score), shared by the
  production validator and the local simulation.
"""
