# Décisions - CaribScope

> Rôle : décisions prises, avec leur justification. Mis à jour : 2026-12-29. Prochain identifiant libre : DEC-007.
> Voir aussi : roadmap.md · todo.md · done.md · work-log.md · pending-decision.md · decisions.md · bugs.md · quality-checklist.md

Aucune décision consignée au 2026-10-18. Les décisions mentionnées dans les anciens documents (niche unique médias et créateurs francophones, validée le 2026-06-03 ; règle acquisition-first ; passage à GA4 ; migration Next.js) n'ont pas d'auteur ni de date de validation vérifiables : elles sont dans pending-decision.md (DEC-002, DEC-004, DEC-006) pour confirmation.

## DEC-005 · Domaine : `caribscope.tafrap.fr`, l'ancien en 301 · 2026-12-29 · `Décidée`
- Décidé par : Dimitri Aigle, le 2026-12-29 (« on peut le passer à tafrap », sur recommandation de l'agent), enregistrement DNS créé par lui le même jour.
- Contexte : `fwicss.fr` répond 503, le site portait déjà le crédit « Réalisé par TAFRAP Studio ».
- Choix : option nouvelle, sous-domaine de tafrap.fr (même serveur 191.45.19.228, même hébergeur DNS). `caribscope.fwicss.fr` et `www.` restent servis et redirigés en 301 par l'application, au moins un an.
- Reste ouvert : le nom « CaribScope » (homonyme possible d'un magazine de la Caribbean Broadcasting Union, option C d'origine), non tranché.
- Conséquences : TASK-008 (www) couverte côté application ; Search Console à refaire sur le nouveau domaine ; Caribscope devient une réalisation TAFRAP (fiche sur tafrap.fr à prévoir).
