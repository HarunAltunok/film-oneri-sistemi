"""HSTU (Zhai ve ark., Meta, 2024 - "Actions Speak Louder than Words: Trillion-Parameter Sequential
Transducers for Generative Recommendations") - sade, saf PyTorch surumu.

SASRec'ten uc temel farki:
  1) Softmax yerine SiLU dikkat: dikkat agirliklari toplami 1'e zorlanmaz; "kac film onemli" bilgisi korunur.
     Agirliklar izinli konum sayisina bolunur (ortalama gibi).
  2) Goreli konum ve ZAMAN egilimi (bias): iki film arasindaki sira farki ve gecen sure (log kovalari) dikkat
     skoruna eklenir. MovieLens'te ayni oturumda (ayni gun) puanlanan filmler birbirini daha cok etkileyebilir.
  3) Kapili cikis: Y = f2( Norm(A V) * U ). U, dikkat sonucunu oge oge "acip kapatan" ogrenilen bir kapidir.
     Ayri bir ileri besleme (feed-forward) katmani yoktur.

Girdi/cikti bicimi SASRec ile aynidir (bkz. sasrec.py). Meta'nin hizli GPU cekirdekleri yerine sade matris
islemleri kullanilir; L = 200 icin bu yeterince hizlidir.
"""
from __future__ import annotations

import torch
import torch.nn.functional as F
from torch import nn

from sasrec import film_emb_baslat, yasak_maske

ZAMAN_KOVA = 40     # log2(saniye + 1) kovalari: 0 (ayni saniye) ... ~30 (30 yildan fazla)


class HSTUKatmani(nn.Module):
    def __init__(self, boyut: int, kafa: int, uzunluk: int, dropout: float):
        super().__init__()
        self.kafa = kafa
        self.giris_norm = nn.LayerNorm(boyut)
        self.f1 = nn.Linear(boyut, 4 * boyut)          # tek seferde U, V, Q, K
        self.cikis_norm = nn.LayerNorm(boyut)
        self.f2 = nn.Linear(boyut, boyut)
        self.konum_egilim = nn.Embedding(uzunluk, kafa)     # sira farki (i - j) -> her baslik icin bir sayi
        self.zaman_egilim = nn.Embedding(ZAMAN_KOVA, kafa)  # gecen sure kovasi -> her baslik icin bir sayi
        self.dropout = nn.Dropout(dropout)

    def forward(self, x, izin, zaman_kova, konum_fark):
        B, L, D = x.shape
        H, d = self.kafa, D // self.kafa
        u, v, q, k = F.silu(self.f1(self.giris_norm(x))).chunk(4, dim=-1)
        q, k, v = (t.reshape(B, L, H, d).transpose(1, 2) for t in (q, k, v))    # (B, H, L, d)

        skor = q @ k.transpose(-1, -2) / d ** 0.5                                 # (B, H, L, L)
        skor = skor + self.konum_egilim(konum_fark).permute(2, 0, 1)[None]       # (1, H, L, L)
        skor = skor + self.zaman_egilim(zaman_kova).permute(0, 3, 1, 2)           # (B, H, L, L)
        A = F.silu(skor) * izin[:, None]                                          # yasak konumlar sifir
        A = A / izin.sum(-1, keepdim=True).clamp(min=1)[:, None]                  # izinli konum sayisina bol

        y = (A @ v).transpose(1, 2).reshape(B, L, D)
        y = self.f2(self.dropout(self.cikis_norm(y) * u))
        return x + y                                                              # artik (residual) baglanti


class HSTU(nn.Module):
    def __init__(self, n_film: int, uzunluk: int = 200, boyut: int = 128, katman: int = 2, kafa: int = 2,
                 dropout: float = 0.2):
        super().__init__()
        self.boyut = boyut
        self.film_emb = nn.Embedding(n_film + 1, boyut, padding_idx=0)
        film_emb_baslat(self.film_emb, boyut)
        self.dropout = nn.Dropout(dropout)
        self.katmanlar = nn.ModuleList([HSTUKatmani(boyut, kafa, uzunluk, dropout) for _ in range(katman)])
        self.son_norm = nn.LayerNorm(boyut)

    def forward(self, filmler: torch.Tensor, zamanlar: torch.Tensor) -> torch.Tensor:
        L = filmler.shape[1]
        bos = filmler == 0
        izin = (~yasak_maske(bos)).to(torch.float32)                               # (B, L, L) 1 = bakabilir

        # Gecen sure kovasi: |t_i - t_j| saniyenin log2'si. Ayni saniye -> 0, bir gun -> ~16, bir yil -> ~25.
        dt = (zamanlar[:, :, None] - zamanlar[:, None, :]).abs().to(torch.float32)
        zaman_kova = torch.log2(dt + 1).floor().long().clamp(0, ZAMAN_KOVA - 1)
        # Sira farki: i - j (gelecek konumlar zaten maskeli; negatifler 0'a kirpilir)
        konum = torch.arange(L, device=filmler.device)
        konum_fark = (konum[:, None] - konum[None, :]).clamp(0, L - 1)

        x = self.film_emb(filmler) * self.boyut ** 0.5
        x = self.dropout(x) * (~bos).unsqueeze(-1)
        for katman in self.katmanlar:
            x = katman(x, izin, zaman_kova, konum_fark)
        return self.son_norm(x)

    def film_vektorleri(self) -> torch.Tensor:
        return self.film_emb.weight[1:]
