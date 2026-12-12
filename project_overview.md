# FinPulse AI: Project Overview (my notes)

## What it is
FinPulse AI is a tool that helps a company's customer-feedback team (the ORM team)
read, sort, answer and monitor thousands of customer complaints. AI does the
repetitive work and humans make the final decisions.

The company is fictional (FinPulse Pay). All data is synthetic demo data.

## The problem
A payments company gets hundreds or thousands of complaints a day, such as
"payment failed but money deducted" or "refund not received". Doing this by hand
is slow, tiring and inconsistent.

## The jobs the app does
1. Collect: upload a CSV of complaints, validate it, store it in PostgreSQL. (Phase 1, done)
2. Understand: classify category, sentiment and priority. (Phase 2, done)
3. Show: dashboard with charts and filters. (Phase 2, done)
4. Warn: detect unusual spikes in complaints. (Phase 2, done)
5. Reply: find the relevant policy (RAG) and draft a cited reply. (Phase 3, next)
6. Investigate: an AI agent (LangGraph) gathers evidence for one complaint. (Phase 4)
7. Report: daily and weekly management reports. (Phase 5)

## Design rules
- The AI assists. It never issues refunds, changes transactions or sends replies alone.
- Three kinds of information are kept separate:
  verified facts (database), retrieved evidence (policy documents), AI guesses.
- Low-confidence or financial-impact cases go to a human reviewer.

## Tech stack
Python 3.12, FastAPI (backend), Streamlit + Plotly (frontend),
PostgreSQL + pgvector (database), SQLAlchemy + Alembic (ORM and migrations),
scikit-learn (ML), pytest (tests), Git + GitHub.

## Key results so far (honest numbers)
- Rules on the template data: 99.9% accuracy (NOT a real result, tuned on that data).
- Rules on 33 hand-written messages: 42.4% accuracy.
- TF-IDF + logistic regression on the same 33 messages: 84.8% accuracy.
- Review threshold chosen from data: 0.20 (about 79% auto-handled at 92% accuracy).
- Risk detector found the planted UPI spike (104 vs 3.7 expected) with no false alerts.
- Caveat: small test set, synthetic data, so this does not prove real-world performance.

## Project layout
app/api/routes   API endpoints
app/services     business logic (ingestion, classification, analytics, risk)
app/ai           rules.py and classifier.py
app/db           models, session, migrations
frontend         Streamlit pages
scripts          data generation, training, evaluation
tests            pytest tests
data/sample      demo CSV files

## Daily routine
1. brew services list | grep postgres   (want: started)
2. cd ~/projects/finpulse-ai && source .venv/bin/activate
3. Backend:  uvicorn app.main:app --reload
4. Frontend: streamlit run frontend/app.py
5. Tests:    PYTHONPATH=. python -m pytest -q   (always use python -m pytest)

## Next: Phase 3 (RAG copilot)
Fictional policy documents, chunking, embeddings, pgvector search,
cited draft replies, human approval.