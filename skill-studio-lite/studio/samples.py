"""Two example skills loaded on first start, so authors and reviewers have something to look at."""

BROKERAGE = dict(
    picks=dict(name="Brokerage transition assessment", domains=["brokerage_transition", "programs", "fees"],
               actions=["evaluate", "compare"],
               intents=["conversion_suitability_assess"],
               capabilities=["conversion.assess"]),
    sections=dict(
        purpose="Help an advisor assess whether a household's brokerage accounts should be considered for a move to an "
                "Advisory program. This is an assessment, not an instruction to convert or trade.",
        when_to_use="Should this client move to Advisory?\nIs it worth exploring Advisory for these brokerage accounts?\n"
                    "What are the reasons for and against conversion?",
        information_needed="The client and the brokerage accounts being considered (account scope).\n"
                           "The client's investment objectives, restrictions, holdings, costs and committed withdrawals.",
        procedure="1. Review the brokerage accounts in scope: concentration, uncommitted excess cash, allocation drift.\n"
                  "2. Do not use an issue that exists only in an advisory account as the reason to convert.\n"
                  "3. Check program eligibility; distinguish qualified, conditional, ineligible and needs review.\n"
                  "4. Compare current and proposed recurring costs on the same assets; show one-time costs separately.\n"
                  "5. Explain the client benefit, trade-offs and alternatives; fees alone do not settle the question.",
        exceptions="If cost basis is missing, say which lots and do not estimate the tax.\n"
                   "If eligibility is unknown, show it as needs review and name the missing information.\n"
                   "If the target program is not known, ask the advisor which program before comparing fees.",
        output="Assessment status\nRationale\nProgram qualification and conditions\nCost comparison\nTransition constraints\n"
               "Alternatives\nNext steps",
        never="Never submit a proposal or place a trade.\nNever contact the client.\nNever say the client is eligible when eligibility is unknown.",
        examples="Should Whitaker move to Advisory? | conversion.assess\n"
                 "Is it worth exploring Advisory for the Varga brokerage accounts? | conversion.assess\n"
                 "Can Whitaker move to Advisory? | not eligibility.evaluate",
    ),
    answers={"move": "assess whether to move", "concentrat": "share of the brokerage accounts in scope",
             "cash": "idle cash after committed withdrawals (uncommitted excess cash)"},
    owner="Program management",
)

CLIENT_LISTS = dict(
    picks=dict(name="Client lists", domains=["opportunities", "liquidity"], actions=["discover"],
               intents=["client_list_build", "idle_cash_screen"], capabilities=["monitoring.book_screen"]),
    sections=dict(
        purpose="Build a list of the advisor's own clients from criteria typed in plain words, using only the published "
                "screenable fields, and show the reading before anything runs.",
        when_to_use="Which of my clients are off the CIO view with no meeting booked?\nWho has idle cash above a threshold?\n"
                    "Open my saved list",
        information_needed="The advisor's book and the criteria.",
        procedure="1. Translate the request into criteria using only fields on the published field list.\n"
                  "2. Show the reading in plain words and ask the advisor to confirm before running.\n"
                  "3. If a word has two meanings, show both readings and ask which.\n"
                  "4. Report matches with their values, clients that couldn't be checked, and clients left out by a later condition.",
        exceptions="If a field is missing for a client, list the client as couldn't check and name the field.\n"
                   "If the request uses a field that isn't screenable, stop and say which open question blocks it.",
        output="Reading\nMatches\nCouldn't check\nLeft out\nOffer to save or create work items",
        never="Never rank the list or present it as a recommendation.\nNever save the list unless the advisor asks.\nNever use personal attributes.",
        examples="Which of my clients are more than 10 points off the CIO view and have no meeting booked? | monitoring.book_screen\n"
                 "Clients with idle cash above the firm's minimum | monitoring.book_screen\n"
                 "Why is Whitaker flagged for concentration? | not opportunity.explain",
    ),
    answers={"cash": "idle cash after committed withdrawals (uncommitted excess cash)"},
    owner="Advisor practice",
)

SAMPLES = [("dana", BROKERAGE), ("dana", CLIENT_LISTS)]


def load(studio):
    from . import db
    if db.list_skills(studio.con):
        return
    for actor, s in SAMPLES:
        studio.save(actor, s["picks"], s["sections"], s["answers"], s["owner"], note="sample")
