"""Soft-cap actuation-gap response model."""

from __future__ import annotations

import torch
from torch import nn


class ActuationGapModel(nn.Module):
    """Learned residual linking requested PRB intents to realized allocations.

    The model outputs a bounded residual that is added to the requested
    intent to form the predicted realized allocation.
    """

    def __init__(
        self,
        intent_dim: int,
        context_dim: int,
        hidden_dim: int = 64,
        num_layers: int = 2,
        dropout: float = 0.1,
        clip_output: bool = True,
    ) -> None:
        super().__init__()
        self.clip_output = clip_output
        self.encoder = nn.LSTM(
            input_size=intent_dim + context_dim,
            hidden_size=hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0.0,
        )
        self.head = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, intent_dim),
        )

    def forward(
        self,
        requested: torch.Tensor,
        context: torch.Tensor,
    ) -> torch.Tensor:
        """Predict realized allocation given requested intent and context.

        requested: (batch, time, intent_dim)
        context:   (batch, time, context_dim)
        returns:   (batch, time, intent_dim)
        """
        x = torch.cat([requested, context], dim=-1)
        h, _ = self.encoder(x)
        residual = self.head(h)
        if self.clip_output:
            residual = torch.tanh(residual) * requested.abs()
        return requested + residual
