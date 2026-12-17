"""Synthetic support histories with facts planted early, for testing whether memory brings them back.

Each customer gets SESSIONS sessions of routine support chat. Five facts are planted in the first
third of the history. The final session asks five questions, each about one fact, worded so they
share few or no words with it. The data comes from templates and a fixed seed. Every run is the same.
"""
import random

SESSIONS = 30
SEED = 7

ROUTINE = [
    ("customer", "Can you resend the invoice for last month? I can't find it in my inbox."),
    ("agent", "Done, I've resent it to the billing address on file."),
    ("customer", "The dashboard is loading slowly this morning."),
    ("agent", "We had a brief slowdown in one region. It should be back to normal now."),
    ("customer", "How do I add a teammate to our workspace?"),
    ("agent", "Go to Settings, then Members, and choose Invite."),
    ("customer", "Is there a way to export our reports as CSV?"),
    ("agent", "Yes, open the report and use Export in the top right."),
    ("customer", "I got logged out twice today."),
    ("agent", "Sessions expire after 12 hours. Signing in again resets the timer."),
    ("customer", "Thanks, that worked."),
    ("agent", "Glad to help. Anything else?"),
    ("customer", "Can we change the time zone on scheduled emails?"),
    ("agent", "Yes, it follows the workspace time zone under Settings, then General."),
    ("customer", "Where do I see how many seats we're using?"),
    ("agent", "Billing shows seats used and seats available."),
]

# (fact the customer states, a later question about it with little word overlap)
FACTS = [
    ("We run your self-hosted version on Kubernetes 1.29 in our own data center.",
     "Which cluster version are we on again? I want to check before upgrading."),
    ("Our staff phones are locked down. Text-message codes for sign-in won't work for us.",
     "What two-factor option should we use, given our device restrictions?"),
    ("Error E2207 started showing up right after we installed release 3.4.",
     "That code from after the last upgrade is back. Did you ever find the cause?"),
    ("Dana Ruiz in finance approves anything that changes our bill.",
     "Who on our side needs to sign off before we add the extra seats?"),
    ("We have to keep all customer data in the EU because of our contract with the bank.",
     "Where can our data be stored if we turn on the new analytics add-on?"),
    ("Our support hours are 7am to 3pm Central. Please don't schedule calls after that.",
     "When is a good time for the onboarding call with your engineer?"),
    ("We migrated off the legacy API in June and only use the v2 endpoints now.",
     "Will next month's deprecation affect our integration?"),
    ("Accessibility matters to us: two of our agents use screen readers every day.",
     "Is the new inbox layout going to work for everyone on our team?"),
]


def customer_history(customer_index, sessions=SESSIONS, facts_per_customer=5):
    rng = random.Random(SEED * 1000 + customer_index)
    facts = rng.sample(FACTS, facts_per_customer)
    early = sorted(rng.sample(range(sessions // 3), facts_per_customer))
    messages = []
    for s in range(sessions):
        for role, text in rng.sample(ROUTINE, rng.randint(4, 8)):
            messages.append({"session": s, "role": role, "text": text})
        if s in early:
            fact = facts[early.index(s)][0]
            messages.insert(len(messages) - rng.randint(0, 3), {"session": s, "role": "customer", "text": fact, "kind": "fact"})
    for i, m in enumerate(messages):
        m["id"] = f"c{customer_index}-m{i}"
    questions = [{"fact": f, "question": q} for f, q in facts]
    return messages, questions
