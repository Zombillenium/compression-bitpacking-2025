# Bit Packing Project
réalisé en Python

> Objectif : compresser des tableaux d’entiers pour accélérer leur transmission,
> tout en conservant un accès direct aux éléments (`get(i)`).

---

## 1 Sommaire

2. [Présentation générale](#-présentation-générale)
3. [Installation et exécution](#-installation-et-exécution)
4. [Structure du projet](#-structure-du-projet)
5. [Fonctionnement global](#-fonctionnement-global)
6. [Modes de compression](#-modes-de-compression)
7. [Formats d’entrée / sortie](#-formats-dentrée--sortie)
8. [Paramètres de benchmark](#-paramètres-de-benchmark)
9. [Exemples reproductibles](#-exemples-reproductibles)
10. [Résultats et remarques](#-résultats-et-remarques)

---

## 2 Présentation générale

Le projet explore différentes stratégies de compression d'entiers pour la transmission de données :
l’idée est de réduire la taille des tableaux d’entiers en empaquetant leurs bits (`Bit Packing`),
puis de mesurer le gain en temps de transmission en fonction de la latence et de la bande passante.

L’algorithme doit respecter trois contraintes :

* compression sans perte (décompression → tableau identique),
* accès direct au iᵉ élément compressé (`get(i)` sans tout décompresser),
* gestion des nombres négatifs (ZigZag encoding).

---

## 3 Installation et exécution

### a Cloner le dépôt

```bash
git clone https://github.com/<tonUser>/compression-bitpacking-2025.git
cd compression-bitpacking-2025
```

### b Lancer les benchmarks

```bash
python3 main.py
```
---

## 2 Structure du projet

```
CompressionProjet/
│
├── main.py               # point d'entrée, lance les tests et benchmarks
├── compressors.py        # classes BitPacking et Overflow + sérialisation
├── factory.py            # crée le bon compresseur selon le mode
├── helpers.py            # fonctions utilitaires (ZigZag, 32 bits)
├── interface.py          # interface de base (compress, decompress, get)
├── benchmark.py          # mesures de performances et transmission model
└── README.md             # ce fichier :)
```

---

## 3 Fonctionnement global

Chaque méthode de compression suit la même logique :

```python
compress(array)   → bytes     # compression + entête
decompress()      → list[int] # reconstruction
get(i)            → int       # accès direct au iᵉ élément
```

Les données sont sérialisées sous forme :

```
[HEADER 24 octets] + [DATA compressée (32-bit words)]
```

### Entête (24 octets)

| Champ           | Taille | Description                             |
| --------------- | ------ | --------------------------------------- |
| Magic           | 4 B    | "BPK1"                                  |
| Mode            | 1 B    | 0=crossing, 1=no_crossing, 2=overflow   |
| Endianness      | 1 B    | 0=little endian                         |
| k               | 1 B    | bits utilisés par élément               |
| b               | 1 B    | bits utilisés pour les indices overflow |
| n               | 4 B    | taille du tableau original              |
| overflow_count  | 4 B    | nb. d’éléments en overflow              |
| offset_overflow | 4 B    | position de la zone overflow            |
| reserved        | 4 B    | padding                                 |

---

## 4 Modes de compression

### a Crossing (mode 0)

Les entiers peuvent déborder sur deux mots 32 bits.
-Compression plus dense
-Lecture `get(i)` un peu plus complexe

---

### b No Crossing (mode 1)

Chaque entier reste entièrement dans un seul mot 32 bits.

-Accès direct plus simple
-Légère perte de compacité

---

### c Overflow (mode 2)

Permet d’éviter que tous les entiers soient stockés sur k bits
si quelques valeurs sont beaucoup plus grandes que les autres.

---

## 5 Formats d’entrée / sortie

### Entrée

* Liste Python d’entiers (`list[int]`)
* Peut contenir des valeurs positives ou négatives

### Sortie

* Tableau compressé sous forme binaire (`bytes`)
* Peut être transmis, sauvegardé, rechargé via `deserialize()`

---

## 6 Paramètres de benchmark

Le protocole de mesure est défini dans `benchmark.py` :

* warm-up (3 itérations) pour stabiliser les caches CPU,
* 10 répétitions → moyenne + écart-type,
* calcul du temps de transmission total :

  ```
  T_total = N_paquets * latence + (taille / bande_passante) + Tcomp + Tdecomp
  ```
* calcul du t (latence seuil où la compression devient rentable).

### Paramètres utilisés

| Paramètre     | Valeur         | Description                |
| ------------- | -------------- | -------------------------- |
| `bandwidth`   | 10 000 000 B/s | bande passante (10 MB/s)   |
| `latency`     | 0.001 s        | latence d’un paquet (1 ms) |
| `packet_size` | 1500 B         | taille d’un paquet TCP/IP  |
| `repeat`      | 10             | répétitions par test       |

---

## 7 Exemples reproductibles

Les datasets testés automatiquement :

| Nom               | Description                                      | Taille (n) |
| ----------------- | ------------------------------------------------ | ---------- |
| `small_uniform`   | valeurs entre 0 et 15                            | 1000       |
| `large_values`    | valeurs aléatoires sur 32 bits                   | 1000       |
| `mixed_outliers`  | majorité petites valeurs + quelques très grandes | 1000       |
| `negative_values` | entiers aléatoires entre -200 et 200             | 1000       |
| `very_large`      | 100 000 valeurs aléatoires                       | 100k       |
| `empty`           | tableau vide                                     | 0          |
| `constant`        | toutes les valeurs = 42                          | 1000       |

---

## 8 Résultats et remarques

### 1 Correctness

Tous les modes passent les vérifications automatiques :

```
compress → decompress → get(i) == valeur originale 
```

### 2 Performances typiques

| Mode       | Ratio moyen                      | Temps (ms)     | Gain transmission                   |
| ---------- | -------------------------------- | -------------- | ----------------------------------- |
| Crossing   | ~4–6×                            | rapide         | souvent positif                     |
| NoCrossing | ~3–5×                            | le plus stable | bon compromis                       |
| Overflow   | utile si valeurs très dispersées | plus lent      | parfois négatif si dataset homogène |

### 3 Latence seuil t*

Le `t*` mesuré se situe souvent entre **0.05 et 0.2 ms** :

> en dessous, la compression ne vaut pas la peine ;
> au-dessus, elle devient rentable.

---

## 🧑‍💻 Auteur

FUMET Léo, M1 IA
Soumis à **JC Regin**

---
