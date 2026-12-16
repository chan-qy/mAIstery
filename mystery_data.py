"""Fixed case facts for mAIstery's first fantasy murder mystery."""

OPENING_MESSAGE = (
    "Rain seals the Gilded Griffin inn for the night. At the fourth bell, its "
    "owner, Master Oren Vale, is found dead in the records room. The spring-latch "
    "door locked itself when the last person pulled it shut. Three details stand "
    "out: a torn ledger page on the desk, an overturned cider cup with a "
    "blue-black stain, and a muddy print in the service passage. The watch arrives "
    "at sunset. The three people under suspicion are Elara Voss, the inn's "
    "apothecary; Bram Coalhand, a caravan guard; and Pip Thistlewick, a musician. "
    "Investigate one of these leads or question a suspect before then."
)

SUSPECTS = [
    {
        "name": "Elara Voss",
        "public_description": (
            "an elven apothecary who supplied the inn; she wears plain leather "
            "ankle boots"
        ),
        "role": (
            "She says she was in the kitchen preparing tea at the fourth bell. "
            "She had access to her apothecary kit."
        ),
    },
    {
        "name": "Bram Coalhand",
        "public_description": (
            "a dwarf caravan guard who argued with Oren over missing cargo and "
            "unpaid wages; his boots have broad square iron cleats"
        ),
        "role": (
            "He admits confronting Oren over missing cargo during the third bell. "
            "He claims he returned to the stable before the fourth bell."
        ),
    },
    {
        "name": "Pip Thistlewick",
        "public_description": (
            "a halfling travelling musician who performed in the common room; "
            "Pip wears narrow stage boots with brass crescent nails"
        ),
        "role": (
            "Pip says the audience kept them in the common room through the fourth "
            "bell and denies leaving after the performance began."
        ),
    },
]

CLUES = [
    {
        "id": "ledger",
        "name": "The torn ledger page",
        "detail": (
            "Oren's ledger records Bram's caravan as responsible for a valuable "
            "missing cargo. A margin note says Oren planned to give the watch his "
            "account at sunset and mentions Bram's brass tally token left as "
            "collateral. Bram had a reason to stop Oren; search the desk for the "
            "token to learn why it was left behind."
        ),
        "keywords": ("ledger", "records room", "desk", "paperwork", "torn page"),
    },
    {
        "id": "cup",
        "name": "The stained cider cup",
        "detail": (
            "The blue-black residue is a fictional alchemical poison called "
            "nightglass. Its pigment matches the sealant on Elara's apothecary "
            "vials. Oren's cider carried the poison to him. Search the records-room "
            "hearth for the broken vial cap."
        ),
        "keywords": ("cup", "glass", "drink", "mug", "cider", "stain", "residue"),
    },
    {
        "id": "footprint",
        "name": "The muddy service-passage print",
        "detail": (
            "The narrow print has brass crescent nails, matching Pip's stage "
            "boots. It seems to lead from the records room toward the common room, "
            "making Pip look suspicious. Follow the trail toward the common room "
            "and look for something that explains why Pip was here."
        ),
        "keywords": ("bootprint", "footprint", "mud", "floor", "print", "passage", "tracks"),
    },
    {
        "id": "lyric",
        "name": "Pip's lyric scrap",
        "detail": (
            "The scrap is in Pip's handwriting and contains the line, 'At fourth "
            "bell the old king sleeps.' It sounds like a threat, but the phrase is "
            "from Pip's ballad about a fictional king. The torn edge fits a page of "
            "the lyric folio Oren borrowed. Pip went to the records room before "
            "supper to retrieve the folio, leaving the misleading bootprint."
        ),
        "keywords": ("music", "lyric", "lyrics", "song", "folio", "scrap"),
    },
    {
        "id": "token",
        "name": "Bram's brass caravan token",
        "detail": (
            "The token bears Bram's caravan mark and was left on Oren's desk. It "
            "places Bram in the records room. Bram admits leaving it there during "
            "his third-bell argument about the cargo tally; he says he came to "
            "challenge Oren's false record, not to kill him."
        ),
        "keywords": ("token", "brass", "caravan mark", "coin"),
    },
    {
        "id": "vial_cap",
        "name": "The apothecary vial cap",
        "detail": (
            "A broken cap stamped with Elara's apothecary seal is hidden in the "
            "records-room hearth ash. A trace of the same blue-black sealant is "
            "on the cap and on the cider cup, tying Elara's kit to the poisoned "
            "drink. Ink on the cap mentions a dawn guild hearing; search the "
            "kitchen for the letter."
        ),
        "keywords": ("vial", "cap", "hearth", "ash", "fireplace", "seal"),
    },
    {
        "id": "guild_letter",
        "name": "The charred guild letter",
        "detail": (
            "The letter, hidden beside the kitchen kettle, summons Elara to an "
            "Apothecary Guild hearing at dawn over forged certificates. Oren is "
            "listed as the guild's witness, and his note on the back reads, 'I "
            "will give them the original at dawn.' The kettle beside it is cold "
            "and dry. The letter gives Elara a possible motive, while the kettle "
            "is an unexplained detail for now."
        ),
        "keywords": ("letter", "guild", "hearing", "kettle", "tea", "charred"),
    },
]

INVESTIGATION_LEADS = [
    {"id": "ledger", "label": "Search the torn ledger page", "action": "Search the torn ledger page", "requires": None},
    {"id": "cup", "label": "Inspect the stained cider cup", "action": "Inspect the stained cider cup", "requires": None},
    {"id": "footprint", "label": "Examine the muddy service-passage print", "action": "Examine the muddy service-passage print", "requires": None},
    {"id": "token", "label": "Search the desk for Bram's brass token", "action": "Search the records-room desk for Bram's brass token", "requires": "ledger"},
    {"id": "lyric", "label": "Follow the print to Pip's music folio", "action": "Follow the print and look for Pip's music folio", "requires": "footprint"},
    {"id": "vial_cap", "label": "Search the hearth ash for a vial cap", "action": "Search the records-room hearth ash for a vial cap", "requires": "cup"},
    {"id": "guild_letter", "label": "Look by the kitchen kettle for the guild letter", "action": "Inspect the kitchen kettle and guild letter", "requires": "vial_cap"},
]

CULPRIT = "Elara Voss"

SOLUTION_EXPLANATION = (
    "Elara forged apothecary-guild certificates, and Oren planned to expose her "
    "at a dawn hearing. She poisoned his cider with the fictional poison "
    "nightglass, then left through the service passage and let the spring latch "
    "lock the records-room door behind her. The cup and discarded vial cap tie "
    "her kit to the poison; the charred guild letter establishes her motive and "
    "shows her tea-making alibi was false. Bram's ledger entry and token come "
    "from his earlier third-bell dispute over cargo, while Pip's bootprint and "
    "lyric scrap come from retrieving the folio before supper. Both had reasons "
    "to be near the records room, but neither clue places them there at the "
    "fourth bell."
)
