"""Compare all nonempty 19-line open masks with a count over valid frame pairs."""
from itertools import combinations
import torch


def count(masks):
    payload = torch.arange(512, dtype=torch.int32, device=masks.device)[:, None]
    byte, ov = payload & 255, payload >> 8
    word = byte | ((byte >> 7) * 0xff00)
    parity = torch.tensor([i.bit_count() % 2 for i in range(512)],
                          device=masks.device, dtype=torch.int32)
    tx = (1 << 18) | (parity[payload] << 17) | (ov << 16) | word
    rx = tx ^ ((tx ^ 0xff00) & masks)
    valid = ((rx >> 18) == 1) & (((rx >> 8) & 255) == ((rx >> 7) & 1) * 255)
    valid &= parity[(rx & 255) | ((rx >> 8) & 256)] == ((rx >> 17) & 1)
    same = (rx == tx).sum().item()
    return same, valid.sum().item() - same


def reference():
    # A 1 here means the driver opposes the pull. Opens can only remove ones.
    states = [(n & 65535) ^ 0xff00 | (ov << 16) | (p << 17) | (1 << 18)
              for n in range(-128, 128) for ov in (0, 1)
              for p in [((n & 255).bit_count() + ov) % 2]]
    same = silent = 0
    for src in states:
        choices = 1 << (19 - src.bit_count())
        same += choices - 1  # omit no opens
        silent += choices * sum(dst != src and dst & src == dst for dst in states)
    return same, silent


pins = 1 << torch.arange(19, dtype=torch.int32)
if count(pins) != (4608, 0) or count(pins.cuda()) != (4608, 0):
    raise RuntimeError('single open mismatch')
for k, expected in [(2, (22144, 4608)), (3, (72704, 36864)), (19, (0, 0))]:
    masks = [sum(group) for group in combinations(pins.tolist(), k)]
    if count(torch.tensor(masks, device='cuda', dtype=torch.int32)) != expected:
        raise RuntimeError(f'{k} opens mismatch')
total = 1 << 19
same = silent = 0
for start in range(1, total, 8192):
    a, b = count(torch.arange(start, min(start + 8192, total), device='cuda', dtype=torch.int32))
    same += a
    silent += b
if (same, silent) != reference():
    raise RuntimeError('frame count mismatch')
print(torch.__version__, torch.cuda.get_device_name(), 'same / silent / err',
      same, silent, 512 * (total - 1) - same - silent, 'peak bytes', torch.cuda.max_memory_allocated())
