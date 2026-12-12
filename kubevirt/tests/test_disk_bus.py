"""Unit tests of the kubevirt generator (docs/specs/kubevirt.md); command in the spec's implementation inventory."""

from .. import _build_pool_spec


def test_pool_disk_bus_defaults():
    disks = [
        {"name": "root", "disk": {}},
        {"name": "lun", "lun": {}},
        {"name": "reserved", "lun": {"reservation": True}},
        {"name": "set", "lun": {"reservation": True, "bus": "sata"}},
        {"name": "cd", "cdrom": {}},
    ]
    pool = {"run_strategy": "Always", "spec": {"virtualMachineTemplate": {"spec": {"template": {"spec": {"domain": {"devices": {"disks": disks}}}}}}}}
    got = _build_pool_spec("pool", pool)["virtualMachineTemplate"]["spec"]["template"]["spec"]["domain"]["devices"]["disks"]
    bus = {d["name"]: next(v for k, v in d.items() if k != "name").get("bus") for d in got}
    assert bus == {"root": "virtio", "lun": "virtio", "reserved": "scsi", "set": "sata", "cd": None}, bus
