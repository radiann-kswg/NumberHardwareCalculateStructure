"""Check partial products and grouped shift/add before FP16 normalization."""
import torch


def check(device, first, stop):
    a = torch.arange(first, stop, dtype=torch.int32, device=device)[:, None]
    b = a.T
    expected = a * b
    rows = sum(((a & -(b >> j & 1)) << j) for j in range(11))
    assert torch.equal(rows, expected)
    for width, steps in [(1, 11), (2, 6), (3, 4)]:
        n = width * steps
        state = b  # upper n bits zero, pad input on the left if n = 12
        for _ in range(steps):
            for _ in range(width):
                add = a & -(state & 1)
                # Preserve carry out of the upper half through the shift.
                state = (state + (add << n)) >> 1
        assert torch.equal(state, expected), width
    print(device, first, stop - 1, expected.numel(), 'pairs OK')


if __name__ == '__main__':
    check('cpu', 2032, 2048)
    check('cuda', 2032, 2048)
    check('cuda', 1024, 2048)
    print(torch.__version__, torch.cuda.get_device_name(), torch.cuda.max_memory_allocated())
