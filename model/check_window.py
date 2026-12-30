"""Sweep six independent DC parameters and RC crossing times in small batches."""
import torch


def sweep(device, steps):
    bounds = [(4.75, 5.25), (25839, 26361), (9900, 10100),
              (-1e-5, 1e-5), (-.04, .04), (-.04, .04)]
    result = torch.full((6,), float('inf'), device=device, dtype=torch.float64)
    size = 2**18
    for start in range(0, steps**6, size):
        index = torch.arange(start, min(start + size, steps**6), device=device)
        s, u, d, i, a, b = [
            lo + (index // steps**k % steps).double() * ((hi - lo) / (steps - 1))
            for k, (lo, hi) in enumerate(bounds)]
        r = u * d / (u + d)
        v = (s / u + i) * r
        low, high = .21 * s + a, .34 * s + b
        # Negative crossing times so that min selects the slowest response.
        values = [low - .8, v - low, high - v, 2 - high,
                  r * .0002 * torch.log((v - low) / v),
                  r * .0002 * torch.log((high - v) / (s - v))]
        result = torch.minimum(result, torch.stack([x.min() for x in values]))
    return result.cpu()


if __name__ == '__main__':
    cpu = sweep('cpu', 2)
    torch.testing.assert_close(sweep('cuda', 2), cpu)
    assert cpu[:4].min() > .14
    grid = sweep('cuda', 17)
    torch.testing.assert_close(grid, cpu)
    print(torch.__version__, torch.cuda.get_device_name(), 17**6, grid.tolist(),
          'peak bytes', torch.cuda.max_memory_allocated())
