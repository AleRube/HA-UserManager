# Accesso Utenti

<img src="custom_components/accesso_utenti/brand/icon.png" alt="Icona di Accesso Utenti" width="128">

Integrazione per Home Assistant che crea un interruttore per ogni utente scelto, per abilitare o bloccare il suo accesso anche da un'automazione.

- **Acceso**: l'utente può entrare in Home Assistant e nell'app.
- **Spento**: l'utente è bloccato, le sessioni aperte vengono chiuse e i token revocati (anche quelli a lunga durata). Vengono disabilitati anche i suoi telefoni registrati nell'integrazione App per dispositivi mobili.

Dopo una riattivazione l'utente deve rifare il login.

## Installazione con HACS

1. HACS > menu ⋮ > **Repository personalizzati**.
2. Aggiungi `https://github.com/AleRube/HA-UserManager`, tipo **Integrazione**.
3. Scarica **Accesso Utenti** e riavvia Home Assistant.
4. Impostazioni > Dispositivi e servizi > Aggiungi integrazione > **Accesso Utenti**, poi scegli gli utenti.

Per cambiare gli utenti gestiti usa **Riconfigura** sull'integrazione.

## Sicurezza

- Il proprietario e gli amministratori non si possono bloccare.
- Solo gli amministratori e le automazioni possono usare l'interruttore.
- Un aiutante che comanda l'interruttore tramite automazione può essere azionato da qualsiasi utente attivo.
- Mentre l'utente è bloccato, i sensori e la posizione dei suoi telefoni non sono disponibili.
- Alla riattivazione vengono riabilitati tutti i telefoni dell'utente, compresi quelli disabilitati a mano.

## Esempio: accesso solo in modalità vacanza

```yaml
alias: Accesso ospite in vacanza
triggers:
  - trigger: state
    entity_id: input_boolean.vacanza
    to: ["on", "off"]
  - trigger: homeassistant
    event: start
actions:
  - action: "switch.turn_{{ states('input_boolean.vacanza') }}"
    target:
      entity_id: switch.accesso_ospite
```
