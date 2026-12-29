"""Three kinds of convolutional network for maps of the study box, and a control that sees one cell only (needs PyTorch: the project's `deep` extra).

Every network takes a batch of input maps (batch, inputs, lat, lon) and gives one map of logits (batch, lat, lon): the
sigmoid of a logit is the chance that the cell will be hospitable. Rules: ``docs/accuracy_preregistration.md``, Part L.
"""

from __future__ import annotations

import torch
from torch import nn
from torch.nn import functional as F

DOWN = 8                 # three times half the size


def _layer(a: int, b: int) -> nn.Sequential:
    """One 3 x 3 convolution. Group norm, because eight maps are too few for batch norm."""
    return nn.Sequential(nn.Conv2d(a, b, 3, padding=1, bias=False), nn.GroupNorm(8, b), nn.SiLU())


def _block(a: int, b: int) -> nn.Sequential:
    return nn.Sequential(_layer(a, b), _layer(b, b))


class UNet(nn.Module):
    """Three times down and up again, with the map of every level handed across."""

    def __init__(self, inputs: int, filters: int = 32, drop: float = 0.2):
        super().__init__()
        f = filters
        self.down = nn.ModuleList([_block(inputs, f), _block(f, 2 * f), _block(2 * f, 4 * f)])
        self.bottom = nn.Sequential(_block(4 * f, 8 * f), nn.Dropout2d(drop))
        self.up = nn.ModuleList([_block(8 * f + 4 * f, 4 * f), _block(4 * f + 2 * f, 2 * f), _block(2 * f + f, f)])
        self.head = nn.Conv2d(f, 1, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        h, w = x.shape[-2:]
        x = F.pad(x, (0, -w % DOWN, 0, -h % DOWN))
        across = []
        for block in self.down:
            x = block(x)
            across.append(x)
            x = F.max_pool2d(x, 2)
        x = self.bottom(x)
        for block in self.up:
            x = F.interpolate(x, scale_factor=2, mode="bilinear", align_corners=False)
            x = block(torch.cat([x, across.pop()], dim=1))
        return self.head(x)[:, 0, :h, :w]


class PlainNet(nn.Module):
    """Five layers of 3 x 3 at full size: each cell sees five cells in every direction."""

    def __init__(self, inputs: int, filters: int = 32, drop: float = 0.2):
        super().__init__()
        self.body = nn.Sequential(_layer(inputs, filters), *[_layer(filters, filters) for _ in range(4)], nn.Dropout2d(drop))
        self.head = nn.Conv2d(filters, 1, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.head(self.body(x))[:, 0]


class OwnCell(nn.Module):
    """The control (L7): five layers in which every cell is treated on its own, also in the normalisation, so that nothing of the map gets in."""

    def __init__(self, inputs: int, width: int = 96, drop: float = 0.2):
        super().__init__()
        self.body = nn.Sequential(*[m for i in range(5) for m in (nn.Linear(inputs if i == 0 else width, width, bias=False), nn.LayerNorm(width), nn.SiLU())], nn.Dropout(drop))
        self.head = nn.Linear(width, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.head(self.body(x.permute(0, 2, 3, 1)))[..., 0]


class ConvLSTM(nn.Module):
    """Reads the last periods one after the other, then the fixed maps. `steps`: for each period, oldest first, the places of
    its maps among the inputs; every other input is a fixed map."""

    def __init__(self, inputs: int, steps: list[list[int]], hidden: int = 32, drop: float = 0.2):
        super().__init__()
        self.steps, self.hidden = steps, hidden
        used = {i for s in steps for i in s}
        self.fixed = [i for i in range(inputs) if i not in used]
        self.gates = nn.Conv2d(len(steps[0]) + hidden, 4 * hidden, 3, padding=1)
        self.body = nn.Sequential(_block(hidden + len(self.fixed), hidden), nn.Dropout2d(drop))
        self.head = nn.Conv2d(hidden, 1, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        h = x.new_zeros(x.shape[0], self.hidden, *x.shape[-2:])
        c = torch.zeros_like(h)
        for s in self.steps:
            i, f, o, g = self.gates(torch.cat([x[:, s], h], dim=1)).chunk(4, dim=1)
            c = torch.sigmoid(f + 1) * c + torch.sigmoid(i) * torch.tanh(g)      # + 1: remember at first
            h = torch.sigmoid(o) * torch.tanh(c)
        return self.head(self.body(torch.cat([h, x[:, self.fixed]], dim=1)))[:, 0]


def size(net: nn.Module) -> int:
    """Number of weights that are learned."""
    return sum(p.numel() for p in net.parameters() if p.requires_grad)
