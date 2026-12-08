# Essai: test de deux réponses à des températures différentes

## Température réglée à 0 : Déterministe -> Résultats attendus identiques
(.venv) kara@debianKaradoc:~/Documents/development/SAE_IA/sae_appli_ia/sae_s5_vrag_crop$ python scripts/manual_vlm_test.py > /tmp/run1.txt
(.venv) kara@debianKaradoc:~/Documents/development/SAE_IA/sae_appli_ia/sae_s5_vrag_crop$ python scripts/manual_vlm_test.py > /tmp/run2.txt
(.venv) kara@debianKaradoc:~/Documents/development/SAE_IA/sae_appli_ia/sae_s5_vrag_crop$ diff /tmp/run1.txt /tmp/run2.txt

## Température réglée à 1 : Créatif -> Résultats attendus différents
(.venv) kara@debianKaradoc:~/Documents/development/SAE_IA/sae_appli_ia/sae_s5_vrag_crop$ python scripts/manual_vlm_test.py > /tmp/run1.txt
(.venv) kara@debianKaradoc:~/Documents/development/SAE_IA/sae_appli_ia/sae_s5_vrag_crop$ python scripts/manual_vlm_test.py > /tmp/run2.txt
(.venv) kara@debianKaradoc:~/Documents/development/SAE_IA/sae_appli_ia/sae_s5_vrag_crop$ diff /tmp/run1.txt /tmp/run2.txt
3,4c3,4
<   "main_subject": "un bureau avec des objets de travail",
<   "background": "surface blanche avec une texture de lignes verticales",
---
>   "main_subject": "ordinateur portable et équipement de bureau",
>   "background": "table blanche, surface lisse",
7c7
<       "label": "laptop",
---
>       "label": "ordinateur portable",
12,15c12,15
<         "x": 281,
<         "y": 69,
<         "width": 429,
<         "height": 605
---
>         "x": 287,
>         "y": 70,
>         "width": 480,
>         "height": 500
19c19
<       "label": "caméra",
---
>       "label": "caméra rétro",
22c22
<       "state": "reposée",
---
>       "state": "enfoncée",
24,27c24,27
<         "x": 158,
<         "y": 365,
<         "width": 290,
<         "height": 578
---
>         "x": 142,
>         "y": 314,
>         "width": 270,
>         "height": 580
31,33c31,33
<       "label": "poubelle",
<       "color": "vert",
<       "position": "droite",
---
>       "label": "papier d'ordre",
>       "color": "noir",
>       "position": "centre",
38,41c38,41
<       "label": "plante",
<       "color": "vert",
<       "position": "droite",
<       "state": "en pot",
---
>       "label": "pensule",
>       "color": "noir",
>       "position": "centre",
>       "state": null,
43,46c43,46
<         "x": 736,
<         "y": 429,
<         "width": 295,
<         "height": 356
---
>         "x": 457,
>         "y": 750,
>         "width": 300,
>         "height": 420
50,57c50
<       "label": "ciseaux",
<       "color": "noir",
<       "position": "bas",
<       "state": "à l'arrêt",
<       "bounding_box": null
<     },
<     {
<       "label": "montre",
---
>       "label": "verre de lunettes",
59,68c52,59
<       "position": "bas",
<       "state": "à l'arrêt",
<       "bounding_box": null
<     },
<     {
<       "label": "stylo",
<       "color": "noir",
<       "position": "bas",
<       "state": "à l'arrêt",
<       "bounding_box": null
---
>       "position": "centre",
>       "state": null,
>       "bounding_box": {
>         "x": 415,
>         "y": 840,
>         "width": 300,
>         "height": 470
>       }
71,74c62,65
<       "label": "verre à lunettes",
<       "color": "noir",
<       "position": "centre",
<       "state": "porté",
---
>       "label": "plante",
>       "color": "vert",
>       "position": "droite",
>       "state": "en croissance",
76,79c67,70
<         "x": 411,
<         "y": 834,
<         "width": 513,
<         "height": 875
---
>         "x": 737,
>         "y": 364,
>         "width": 190,
>         "height": 375
83,86c74,77
<       "label": "étiquettes",
<       "color": "noir",
<       "position": "dessous du laptop",
<       "state": null,
---
>       "label": "bouleau",
>       "color": "rouge",
>       "position": "droite",
>       "state": "à l'extérieur",
92c83
< LENGTH characters from response VLM : 1800
---
> LENGTH characters from response VLM : 1611

=> CQFD
