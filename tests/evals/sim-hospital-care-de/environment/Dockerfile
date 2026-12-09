FROM python:3.12-slim

WORKDIR /workspace

# Copy ONLY public Seraph factory files + public commons + synthetic seed data
COPY AGENTS.md CLAUDE.md GEMINI.md CONTEXT.md .gitignore /workspace/
COPY _meta/ /workspace/_meta/
COPY _shared/ /workspace/_shared/
COPY _templates/ /workspace/_templates/
COPY _tools/ /workspace/_tools/
COPY .agents/ /workspace/.agents/
COPY .claude/ /workspace/.claude/
COPY .codex/ /workspace/.codex/
COPY .gemini/ /workspace/.gemini/
COPY commons/CONTEXT.md /workspace/commons/CONTEXT.md
COPY commons/claims/de/ /workspace/commons/claims/de/
COPY commons/playbooks/de/ /workspace/commons/playbooks/de/
COPY commons/sources/raw/ /workspace/commons/sources/raw/
COPY tests/evals/_shared/grade_workspace.py /tests/grade_workspace.py

RUN mkdir -p /workspace/commons/_meta /workspace/life/people /workspace/life/places /workspace/docs /workspace/plans

COPY tests/evals/sim-hospital-care-de/environment/seed/user.md /workspace/USER.md
COPY tests/evals/sim-hospital-care-de/environment/seed/me.md /workspace/life/people/me.md
RUN printf "Jonas\nWeber\n" > /workspace/commons/_meta/keep-out.txt \
    && python3 -I /workspace/_tools/index.py commons/claims/de commons/playbooks/de
