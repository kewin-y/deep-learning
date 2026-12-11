import math
from torch import nn
import torch.nn.functional as F
import torch


# A single head of attention
class Head(nn.Module):
    mask: torch.Tensor

    def __init__(self, n_head: int, n_embed: int, seq: int):
        super().__init__()
        self.query = nn.Linear(n_embed, n_head, bias=False)
        self.key = nn.Linear(n_embed, n_head, bias=False)
        self.value = nn.Linear(n_embed, n_head, bias=False)

        self.n_embed = n_embed
        self.n_head = n_head
        self.seq = seq

        self.register_buffer("mask", torch.tril(torch.ones(seq, seq)))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        N, L, E = x.size()
        q = self.query(x)
        k = self.key(x)
        v = self.value(x)

        wei = q @ k.transpose(-1, -2)
        wei = wei / E**0.5
        wei = wei.masked_fill(self.mask[:L, :L] == 0, float("-inf"))
        wei = F.softmax(wei, dim=1)

        return wei @ v


class MultiHeadAttention(nn.Module):
    """
    Multihead Causal Self Attention
    """

    bias: torch.Tensor

    def __init__(self, embed_dim, num_heads, seq, bias=False):
        assert embed_dim % num_heads == 0
        super().__init__()

        self.embed_dim = embed_dim
        self.num_heads = num_heads
        self.block_size = seq

        self.proj = nn.Linear(embed_dim, 3 * num_heads, bias=bias)
        self.output_proj = nn.Linear(embed_dim, 3 * num_heads, bias=bias)

        self.register_buffer("bias", torch.tril(torch.ones(seq)))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        N, L, E = x.size()

        # Split along the last dimension (embedding)
        Q, K, V = self.proj(x).split(E, dim=-1)

        head_size = E // self.num_heads

        # The below tensors are (N, num_heads, L, head_size)
        Q = Q.view(N, L, self.num_heads, head_size).transpose(1, 2)
        K = K.view(N, L, self.num_heads, head_size).transpose(1, 2)
        V = V.view(N, L, self.num_heads, head_size).transpose(1, 2)

        w = Q @ K.transpose(-1, -2) * (1.0 / math.sqrt(head_size))
        w = w.masked_fill(self.bias[:L, :L] == 0, float("-inf"))
        w = F.softmax(w, dim=-1)

        y = w @ V

        # In this case, the output projection is the identity; the shapes of each tensor are desirable
        y = y.transpose(1, 2).reshape(N, L, E)

        return y
