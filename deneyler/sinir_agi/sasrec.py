"""SASRec (Kang & McAuley, 2018) - tam cross-entropy kaybiyla egitilen surumu (2023 yontemi).

Fikir: kullanicinin izledigi filmler bir "cumle", her film bir "kelime" gibi dusunulur. Transformer bu cumleyi
soldan saga okur ve her konumda "siradaki film hangisi?" sorusunu cevaplar. Nedensel (causal) maske sayesinde
bir konum yalnizca kendisini ve oncesini gorur; gelecegi goremez (sizinti olmaz).

Girdi bicimi (egit.py hazirlar):
  filmler : (B, L) tamsayi. 0 = bosluk (padding), 1..n_film = film numarasi + 1. Diziler SAGA yaslidir:
            en yeni film her zaman son konumdadir (L-1). Kisa diziler soldan 0 ile doldurulur.
  zamanlar: (B, L) saniye. SASRec kullanmaz (arayuz HSTU ile ayni olsun diye alir).
Cikti     : (B, L, boyut) gizli vektorler. Skor = gizli vektor . film vektoru (film gomme tablosu paylasilir).
"""
from __future__ import annotations

import torch
from torch import nn


def yasak_maske(bos: torch.Tensor) -> torch.Tensor:
    """(B, L) bosluk maskesinden (B, L, L) dikkat yasagi uretir. True = bakmak yasak.

    Bir konum (i) baska bir konuma (j) su durumlarda bakamaz:
      - j > i            : gelecek (nedensel maske)
      - j bir bosluksa   : anlamsiz konum
    Istisna: her konum kendine bakabilir. Aksi halde bosluk satirlarinda hic izinli konum kalmaz ve softmax NaN verir.
    """
    L = bos.shape[1]
    gelecek = torch.triu(torch.ones(L, L, dtype=torch.bool, device=bos.device), diagonal=1)
    kendisi = torch.eye(L, dtype=torch.bool, device=bos.device)
    return (gelecek[None] | bos[:, None, :]) & ~kendisi[None]


def film_emb_baslat(emb: nn.Embedding, boyut: int) -> None:
    """Film vektorlerini kucuk baslat (std = 1/sqrt(boyut)).

    Ayni tablo hem girdi hem skor icin kullanilir: skor = gizli . film. PyTorch'un varsayilani (std = 1) ile
    ilk skorlar ~sqrt(boyut) buyuklukte olur ve kayip ln(n_film) ~ 9.5 yerine ~27'den baslar; egitim bozulur.
    """
    nn.init.normal_(emb.weight, std=boyut ** -0.5)
    with torch.no_grad():
        emb.weight[0].zero_()                      # bosluk vektoru sifir


class SASRec(nn.Module):
    def __init__(self, n_film: int, uzunluk: int = 200, boyut: int = 128, katman: int = 2, kafa: int = 2,
                 dropout: float = 0.2):
        super().__init__()
        self.boyut, self.kafa = boyut, kafa
        # Film gomme tablosu: her filme ogrenilen bir vektor. 0. satir bosluk icin ve hep sifir kalir.
        self.film_emb = nn.Embedding(n_film + 1, boyut, padding_idx=0)
        film_emb_baslat(self.film_emb, boyut)
        # Konum gomme: "bu film dizinin sonundan kacinci" bilgisini ekler (Transformer sirayi kendiliginden bilmez).
        self.konum_emb = nn.Embedding(uzunluk, boyut)
        self.dropout = nn.Dropout(dropout)
        blok = nn.TransformerEncoderLayer(boyut, kafa, dim_feedforward=4 * boyut, dropout=dropout,
                                          activation="gelu", batch_first=True, norm_first=True)
        self.bloklar = nn.TransformerEncoder(blok, katman, enable_nested_tensor=False)
        self.son_norm = nn.LayerNorm(boyut)

    def forward(self, filmler: torch.Tensor, zamanlar: torch.Tensor | None = None) -> torch.Tensor:
        L = filmler.shape[1]
        bos = filmler == 0
        konum = torch.arange(L, device=filmler.device)
        x = self.film_emb(filmler) * self.boyut ** 0.5 + self.konum_emb(konum)[None]
        x = self.dropout(x) * (~bos).unsqueeze(-1)                     # bosluklar sifir vektor
        # PyTorch her dikkat basligi icin ayri maske ister: (B * kafa, L, L)
        maske = yasak_maske(bos).repeat_interleave(self.kafa, dim=0)
        return self.son_norm(self.bloklar(x, mask=maske))

    def film_vektorleri(self) -> torch.Tensor:
        """Skor icin film vektorleri (bosluk satiri haric): (n_film, boyut)."""
        return self.film_emb.weight[1:]
