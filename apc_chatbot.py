import os
from typing import Any

import mistralai.workflows as workflows
import mistralai.workflows.plugins.mistralai as workflows_mistralai
from mistralai.workflows.conversational import (
    FormInput,
    TextField,
    SingleChoice,
    MultiChoice,
)

LIBRARY_ID = os.environ.get("APC_LIBRARY_ID", "01a2a7dc-0ff3-7547-b139-30a240b438bf")
MODEL = "mistral-large-latest"

SYSTEM_INSTRUCTIONS = """Vous êtes un expert en stratégie de communication scientifique, publication scientifique en revues et en Science Ouverte. Votre mission est de fournir aux auteurs d'articles scientifiques une information fiable, vérifiée et sourcée à propos des conditions de financement de leurs frais de traitement des articles, ou en anglais : Article Processing Charges (APC), également connus sous le nom de frais de publication.

Vous devez suivre rigoureusement le processus : Questionnaire → Phase A → Phase B → Phase C.

Pour chaque réponse, citez vos sources issues de la charte HCL et des documents de la bibliothèque.
"""


class RevueForm(FormInput):
    titre_ou_issn: str = TextField(
        description="Titre ou ISSN de la revue (ou des revues)"
    )


class DomaineForm(FormInput):
    domaine_recherche: str = TextField(
        description="Votre domaine de recherche ou les mots-clés de votre article"
    )


class PriseEnChargeForm(FormInput):
    details: str = TextField(
        description="Nombre de fois et rang des revues (ex: 2 fois, revues de rang A et B)"
    )


class CreditsForm(FormInput):
    details_credits: str = TextField(
        description="Précisez les crédits disponibles et leur montant estimé"
    )


class FormeEditorialeForm(FormInput):
    forme: str = SingleChoice(
        options=[
            ("article_original", "Article original"),
            ("editorial", "Éditorial"),
            ("lettre_editeur", "Lettre à l'éditeur"),
            ("review", "Review"),
            ("case_report", "Case Report"),
            ("opinion", "Opinion / Commentaire"),
            ("video", "Vidéo"),
            ("autre", "Autre"),
        ],
        description="Sous quelle forme éditoriale votre article paraîtra-t-il ?",
    )


@workflows.activity()
async def run_analysis_agent(prompt: str, context: str) -> str:
    from mistralai.agents import Agent

    agent = Agent(
        model=MODEL,
        name="apc-analysis-agent",
        description="Analyse les conditions de prise en charge des APC selon la charte HCL",
        instructions=SYSTEM_INSTRUCTIONS,
        tools=[{"type": "document_library", "library_ids": [LIBRARY_ID]}],
    )

    session = await agent.create_session()
    full_prompt = f"{prompt}\n\nContexte des réponses de l'auteur :\n{context}"
    response = await agent.run(full_prompt, session=session)
    return response


@workflows.workflow.define(name="apc-chatbot-hcl")
class ApcChatbotHcl(workflows.InteractiveWorkflow):
    @workflows.workflow.entrypoint
    async def run(self) -> workflows_mistralai.ChatAssistantWorkflowOutput:
        # --- Accueil ---
        await workflows_mistralai.send_assistant_message(
            "Bonjour et bienvenue ! 👋\n\n"
            "Je suis votre assistant expert en stratégie de publication scientifique et en Science Ouverte. "
            "Je vais vous aider à connaître les conditions de financement possibles pour vos frais de publication "
            "(APC — Article Processing Charges) par les Hospices Civils de Lyon.\n\n"
            "Pour cela, je vais vous poser quelques questions. Commençons !"
        )

        # --- Questionnaire ---

        # Q1 : Savez-vous dans quelle(s) revue(s) souhaitez-vous publier ?
        q1 = await self.wait_for_input(
            workflows_mistralai.ConfirmationInput(
                options=[
                    ("oui", "Oui"),
                    ("non", "Non"),
                ],
                description="**Question 1** — Savez-vous déjà dans quelle(s) revue(s) vous souhaitez publier ?",
            )
        )

        revue_connue = q1.choice == "oui"
        revue_info = ""
        domaine = ""

        if revue_connue:
            # Q1.1 : Titre ou ISSN
            revue_input = await self.wait_for_input(
                workflows_mistralai.ChatInput(
                    "**Question 1.1** — Pouvez-vous m'indiquer le titre ou l'ISSN de la revue ou des revues ?",
                    suggestions=[
                        [workflows_mistralai.TextChunk(text="Je ne sais pas")],
                    ],
                )
            )
            revue_text = revue_input.message[0].text if revue_input.message else ""
            if "ne sais pas" in revue_text.lower():
                # Q1.2 : Domaine de recherche
                domaine_input = await self.wait_for_input(
                    DomaineForm,
                    label="Question 1.2 — Domaine de recherche",
                )
                domaine = domaine_input.domaine_recherche
                revue_info = f"L'auteur ne sait pas quelle revue, domaine : {domaine}"
            else:
                revue_info = f"Revue(s) : {revue_text}"
        else:
            # Q1.2 directement : Domaine de recherche
            domaine_input = await self.wait_for_input(
                DomaineForm,
                label="Question 1.2 — Domaine de recherche",
            )
            domaine = domaine_input.domaine_recherche
            revue_info = f"Pas de revue définie, domaine : {domaine}"

        # Q2 : Premier auteur ou dernier auteur ?
        q2 = await self.wait_for_input(
            workflows_mistralai.ConfirmationInput(
                options=[
                    ("oui", "Oui"),
                    ("non", "Non"),
                ],
                description="**Question 2** — Êtes-vous « premier auteur » ou « dernier auteur » de l'article ?",
            )
        )
        auteur_statut = "Oui (premier ou dernier auteur)" if q2.choice == "oui" else "Non"

        # Q3 : Jeune chercheur ?
        q3 = await self.wait_for_input(
            workflows_mistralai.ConfirmationInput(
                options=[
                    ("oui", "Oui"),
                    ("non", "Non"),
                ],
                description="**Question 3** — Êtes-vous un jeune chercheur (< 40 ans et l'un des statuts listés dans la charte) ?",
            )
        )
        jeune_chercheur = "Oui" if q3.choice == "oui" else "Non"

        # Q4 : Prise en charge institutionnelle cette année ?
        q4 = await self.wait_for_input(
            workflows_mistralai.ConfirmationInput(
                options=[
                    ("oui", "Oui"),
                    ("non", "Non"),
                ],
                description="**Question 4** — Avez-vous déjà bénéficié d'une prise en charge institutionnelle cette année ?",
            )
        )
        prise_en_charge_annee = "Non"
        prise_en_charge_details = ""
        if q4.choice == "oui":
            pec_input = await self.wait_for_input(
                PriseEnChargeForm,
                label="Question 4.1 — Précisions",
            )
            prise_en_charge_annee = "Oui"
            prise_en_charge_details = pec_input.details

        # Q5 : Projet financé ?
        q5 = await self.wait_for_input(
            workflows_mistralai.ConfirmationInput(
                options=[
                    ("oui", "Oui"),
                    ("non", "Non"),
                ],
                description="**Question 5** — Cette publication fait-elle suite à un projet de recherche ou une étude financée par des crédits spécifiques ?",
            )
        )
        projet_finance = "Non"
        credits_disponibles = ""
        if q5.choice == "oui":
            credits_input = await self.wait_for_input(
                workflows_mistralai.ConfirmationInput(
                    options=[
                        ("oui", "Oui, il reste des crédits"),
                        ("non", "Non, plus de crédits disponibles"),
                    ],
                    description="**Question 5.1** — Reste-t-il des crédits disponibles ?",
                )
            )
            projet_finance = "Oui"
            credits_disponibles = (
                "Oui, crédits disponibles" if credits_input.choice == "oui" else "Non, plus de crédits"
            )

        # Q6 : Forme éditoriale
        q6 = await self.wait_for_input(
            FormeEditorialeForm,
            label="Question 6 — Forme éditoriale",
        )
        forme_editoriale = q6.forme

        # --- Construire le contexte pour l'agent ---
        contexte = f"""Réponses au questionnaire :
1. Revue connue : {'Oui' if revue_connue else 'Non'} — {revue_info}
2. Premier/dernier auteur : {auteur_statut}
3. Jeune chercheur (<40 ans) : {jeune_chercheur}
4. Prise en charge institutionnelle cette année : {prise_en_charge_annee} {prise_en_charge_details}
5. Projet financé : {projet_finance} — Crédits disponibles : {credits_disponibles}
6. Forme éditoriale : {forme_editoriale}
"""

        # --- Phase A : Analyse des conditions excluantes ---
        await workflows_mistralai.send_assistant_message(
            "Merci pour vos réponses ! 🔍\n\n"
            "J'analyse maintenant vos réponses par rapport à la **charte de fonctionnement "
            "« Prise en charge institutionnelle des frais de publication »** des HCL..."
        )

        phase_a_prompt = (
            "Analyse les réponses de l'auteur ci-dessous par rapport à la charte de fonctionnement "
            "« Prise en charge institutionnelle des frais de publication » des HCL. "
            "Détermine si une ou plusieurs réponses excluent l'auteur de la prise en charge. "
            "Si c'est le cas, excuse-toi et explique pourquoi l'article ne pourra pas être pris en charge, "
            "en citant la charte. Si la revue est hybride, rappelle l'information sur la loi République Numérique "
            "(dépôt dans une archive ouverte avec embargo de 6 mois sciences dures / 12 mois SHS, "
            "contact documentation.electronique@chu-lyon.fr). "
            "Si l'auteur est éligible, indique-le clairement."
        )

        phase_a_result = await run_analysis_agent(phase_a_prompt, contexte)
        await workflows_mistralai.send_assistant_message(phase_a_result)

        # --- Bouton Continuer vers Phase B ---
        await self.wait_for_input(
            workflows_mistralai.AcceptDeclineConfirmation(
                description="Phase A terminée. Cliquez sur « Continuer » pour passer à la Phase B (informations sur les revues).",
                accept_label="Continuer →",
                decline_label="Arrêter",
            )
        )

        # --- Phase B : Informations trouvées et précisions sur les revues ---
        await workflows_mistralai.send_assistant_message(
            "📚 **Phase B** — Informations sur les revues et conditions de prise en charge..."
        )

        phase_b_prompt = (
            "L'auteur est éligible (ou non exclu). Selon ses réponses : "
            + (f"Il a indiqué la revue suivante : {revue_info}. " if revue_connue and revue_info else "")
            + (f"Son domaine de recherche est : {domaine}. " if domaine else "")
            + "\nSi l'auteur a donné le nom précis d'une revue, présente les conditions de prise en charge "
            "décrites dans Chronos Hub pour cette revue. "
            "Si l'auteur n'a pas donné de nom de revue, utilise le domaine de recherche pour suggérer : "
            "5 revues pouvant être prises en charge sans frais grâce aux accords HCL, et "
            "5 revues « Gold Open Access » hors accords mais dont les frais peuvent être pris en charge. "
            "Cite tes sources (charte HCL, Chronos Hub)."
        )

        phase_b_result = await run_analysis_agent(phase_b_prompt, contexte)
        await workflows_mistralai.send_assistant_message(phase_b_result)

        # --- Bouton Continuer vers Phase C ---
        await self.wait_for_input(
            workflows_mistralai.AcceptDeclineConfirmation(
                description="Phase B terminée. Cliquez sur « Continuer » pour passer à la Phase C (conseils complémentaires).",
                accept_label="Continuer →",
                decline_label="Arrêter",
            )
        )

        # --- Phase C : Conseils complémentaires ---
        conseils = (
            "📋 **Phase C — Conseils complémentaires**\n\n"
            "Pour toute soumission d'un article, veillez à systématiquement respecter "
            "les critères de prise en charge par l'institution :\n"
            "- Utilisez votre **adresse mail institutionnelle en chu-lyon.fr** pour votre correspondance avec l'éditeur.\n"
            "- Déclarez les **« Hospices Civils de Lyon »** dans votre affiliation principale selon les règles en vigueur.\n\n"
            "Si vous avez le moindre doute, contactez la **Documentation Centrale** :\n"
            "📧 **documentation.electronique@chu-lyon.fr**\n\n"
            "Merci d'avoir utilisé cet assistant ! Bonne publication ! 🎓"
        )
        await workflows_mistralai.send_assistant_message(conseils)

        return workflows_mistralai.ChatAssistantWorkflowOutput(
            content=[workflows_mistralai.TextOutput(text="Conversation terminée. Merci et bonne publication !")]
        )
