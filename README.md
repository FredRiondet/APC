# APC HCL Chatbot

Chatbot conversationnel pour guider les auteurs scientifiques des Hospices Civils de Lyon (HCL) dans la détermination des conditions de financement de leurs frais de publication (APC — Article Processing Charges).

## Processus

Questionnaire (6 questions interactives) → Phase A (analyse d'éligibilité vs charte HCL) → Bouton « Continuer » → Phase B (informations revues / Chronos Hub) → Bouton « Continuer » → Phase C (conseils complémentaires).

## Architecture

- **App Mistral** (`mistral init --preset app`) : frontend web + API FastAPI + workflow worker + Postgres
- **Workflow conversationnel** `apc-chatbot-hcl` : orchestration interactive avec `FormInput`, `ConfirmationInput`, `AcceptDeclineConfirmation`
- **Agent RAG** `apc-analysis-agent` (mistral-large-latest) : analyse sourcée via la Library `bibliotheque-apc-hcl`
- **Library** `bibliotheque-apc-hcl` : charte HCL, conditions Chronos Hub, documents de référence

## Développement local

​```bash
mistral dev
​```

## Déploiement

​```bash
git push -u origin main
mistral deploy
​```

## Contact

📧 documentation.electronique@chu-lyon.fr
