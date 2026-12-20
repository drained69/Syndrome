"""Static ONNX checks and exact MAC counting (syndrome.validation.guard)."""


import numpy as np
import onnx
import pytest
from onnx import helper

from syndrome.decoders.mlp import export_reference
from syndrome.validation.guard import ModelRejected, inspect_model
from tests.conftest import D3


def test_guard_counts_macs_exactly(trained):
    _, params, path = trained
    info = inspect_model(path, D3)
    weight_macs = D3.input_width * 1 + sum(params[i].size for i in range(0, len(params), 2))
    assert info.macs_per_shot >= weight_macs
    assert info.macs_per_shot < weight_macs + 1_000  # elementwise work is small


def test_guard_rejects_forbidden_operator(tmp_path, trained):
    _, _, path = trained
    m = onnx.load(str(path))
    m.graph.node.append(helper.make_node("Cast", ["logit"], ["unused"], to=onnx.TensorProto.FLOAT))
    bad = tmp_path / "bad.onnx"
    onnx.save(m, str(bad))
    with pytest.raises(ModelRejected, match="Cast"):
        inspect_model(bad, D3)


def test_guard_rejects_wrong_input_width(tmp_path):
    path = export_reference("sc-d5", tmp_path / "d5.onnx")
    with pytest.raises(ModelRejected, match="input"):
        inspect_model(path, D3)


def test_guard_counts_matmul_applied_to_every_row(tmp_path):
    """Reshaping the input to [batch, k, n] must not let k MatMuls count as one."""
    k, n = 5, D3.input_width // 5
    assert k * n == D3.input_width
    w = helper.make_tensor("w", onnx.TensorProto.FLOAT, [n, 1000], np.zeros(n * 1000, dtype=np.float32))
    shape = helper.make_tensor("s", onnx.TensorProto.INT64, [3], [-1, k, n])
    shape2 = helper.make_tensor("s2", onnx.TensorProto.INT64, [2], [-1, k * 1000])
    w2 = helper.make_tensor("w2", onnx.TensorProto.FLOAT, [k * 1000, 1], np.zeros(k * 1000, dtype=np.float32))
    g = helper.make_graph(
        [helper.make_node("Reshape", ["x", "s"], ["r"]), helper.make_node("MatMul", ["r", "w"], ["h"]),
         helper.make_node("Reshape", ["h", "s2"], ["f"]), helper.make_node("MatMul", ["f", "w2"], ["y"])],
        "g", [helper.make_tensor_value_info("x", onnx.TensorProto.FLOAT, ["b", D3.input_width])],
        [helper.make_tensor_value_info("y", onnx.TensorProto.FLOAT, ["b", 1])], [w, shape, shape2, w2])
    path = tmp_path / "hidden.onnx"
    onnx.save(helper.make_model(g, opset_imports=[helper.make_opsetid("", 17)]), str(path))
    info = inspect_model(path, D3)
    assert info.macs_per_shot >= k * n * 1000 + k * 1000


def test_guard_rejects_models_over_the_largest_budget_before_running(tmp_path):
    """A small file can describe an enormous graph. It must be rejected statically:
    running it would make every validator try to allocate hundreds of gigabytes."""
    n = D3.mac_budget_open  # one MatMul alone already exceeds the open budget
    x = helper.make_tensor_value_info("x", onnx.TensorProto.FLOAT, [None, D3.input_width])
    y = helper.make_tensor_value_info("y", onnx.TensorProto.FLOAT, [None, 1])
    inits = [onnx.numpy_helper.from_array(np.zeros((D3.input_width, 1), np.float32), "w1"),
             onnx.numpy_helper.from_array(np.zeros((1, n), np.float32), "w2"),
             onnx.numpy_helper.from_array(np.zeros((n, 1), np.float32), "w3")]
    g = helper.make_graph([helper.make_node("MatMul", ["x", "w1"], ["h"]),
                           helper.make_node("MatMul", ["h", "w2"], ["big"]),
                           helper.make_node("MatMul", ["big", "w3"], ["y"])], "g", [x], [y], inits)
    path = tmp_path / "bomb.onnx"
    onnx.save(helper.make_model(g, opset_imports=[helper.make_opsetid("", 17)]), str(path))
    with pytest.raises(ModelRejected, match="exceeds the largest budget"):
        inspect_model(path, D3)
