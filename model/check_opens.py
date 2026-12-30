"""Independent analysis of R6. Each set mask bit selects the modeled open level."""
import torch


def classify(mask):
    word = torch.arange(-128, 128, device=mask.device, dtype=torch.int32)[:, None] & 65535
    received = word ^ ((word ^ 0xff00) & mask)
    same = (received == word).sum().item()
    # The nine sign bits must be either all clear or all set.
    err = ((received > 127) & (received < 0xff80)).sum().item()
    return same, received.numel() - same - err, err


pins = 1 << torch.arange(16, dtype=torch.int32)
expected = (2048, 896, 1152)
if classify(pins) != expected or classify(pins.cuda()) != expected:
    raise RuntimeError('single open mismatch')
masks = torch.arange(1, 65536, dtype=torch.int32, device='cuda')
counts = classify(masks)
print(torch.__version__, torch.cuda.get_device_name(), 'same / silent / err', counts)
print('peak bytes', torch.cuda.max_memory_allocated())
# For nonnegative words all eight high pins must stay connected.
# For negative words only D7 has to stay connected for a valid extension.
valid = 128 * (2**8 + 2**15 - 2)
# Each low data bit permits (0,connected), (0,open), (1,connected).
same = (2 + 2**8) * 3**7 - 256
if counts != (same, valid - same, 256 * 65535 - valid):
    raise RuntimeError('open-mask enumeration mismatch')
