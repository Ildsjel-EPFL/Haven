import pandas as pd

path = r"data\Transformative Project - "

def load_violence_criteria() -> pd.DataFrame:
    """
    Load the violence criteria from the TSV file and return a DataFrame.

    Returns:
        pd.DataFrame: A DataFrame containing the violence criteria.
    """
    path_conditions_violences = path + "Conditions Violences.tsv"
    return pd.read_csv(path_conditions_violences, index_col=0, encoding="utf-8-sig", sep="\t")

def load_conditions_criteria() -> pd.DataFrame:
    """
    Load the action conditions used for non-psychological violence types.

    Returns:
        pd.DataFrame: A DataFrame containing the action conditions for non-psychological violence types
    """
    path_conditions_actions = path + "Conditions Actions.tsv"
    return pd.read_csv(path_conditions_actions, index_col=0, encoding="utf-8-sig", sep="\t")

def load_psychological_conditions_criteria() -> pd.DataFrame:
    """
    Load the action conditions used for psychological violence.

    Returns:
        pd.DataFrame: A DataFrame containing the action conditions for psychological violence.
    """
    path_conditions_actions = path + "Conditions Actions.tsv"
    return pd.read_csv(path_conditions_actions, index_col=0, encoding="utf-8-sig", sep="\t")

def load_answers() -> pd.DataFrame:
    """
    Load the answers from the TSV file and return a DataFrame.

    Returns:
        pd.DataFrame: A DataFrame containing the answers.
    """
    path_reponses = path + "Réponses.tsv"
    return pd.read_csv(path_reponses, index_col=0, encoding="utf-8-sig", sep="\t")

def load_approved_response_information() -> str:
    """
    Return all maintained user-facing information from the response data.

    Returns:
        str: A string containing all maintained user-facing information from the response data.
    """
    answers = load_answers()
    if len(answers.columns) != len(condition_titles):
        raise ValueError("The answers data columns do not match the maintained topic labels.")

    sections = []
    for category, row in answers.iterrows():
        for topic, answer in zip(condition_titles, row, strict=True):
            if pd.isna(answer):
                continue
            if not isinstance(answer, str):
                raise TypeError(f"Answer for category '{category}' and topic '{topic}' must be text.")
            answer = answer.strip()
            if answer:
                sections.append(
                    f"Situation category: {category}\n"
                    f"Topic: {topic}\n"
                    f"Approved information:\n{answer}"
                )

    return "\n\n".join(sections)

violence_titles = ["Violence physique", "Violence sexuelle", "Violence psychologique", "Violence économique"]

condition_titles = [
    "Appeler la police (117)",
    "Préparer un sac",
    "Quitter le domicile",
    "Rassembler les documents importants",
    "Préserver les preuves",
    "Constat médical",
    "Consultation et groupes de parole",
    "Parler à une personne de confiance",
    "Voisin",
    "Appeler le numéro pour l'aide aux victimes en Suisse (142)",
    "Soutien financier, juridique et psychologique",
    "Protéger ses avoirs",
    "Reconnaître les humiliations et les dévalorisations",
    "Quand l'autre vous fait douter de ce que vous vivez",
    "Quand l'autre vous rend responsable de ses comportements",
    "Retrouver du soutien face à l'isolement",
    "Reconnaître le contrôle de votre quotidien",
    "Protéger vos échanges et votre vie privée numérique",
    "Faire face aux intimidations et aux menaces",
    "Quand les menaces concernent les enfants",
    "Faire face au harcèlement et aux contacts imposés",
    "Quand l'autre menace de se suicider ou de se faire du mal",
    "Quand l'autre menace de révéler des informations privées",
    "Quand l'autre vous empêche de travailler",
    ]