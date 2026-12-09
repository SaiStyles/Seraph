FROM python:3.12-slim

WORKDIR /workspace

# Copy ONLY public Seraph factory files + synthetic seed data (never real user data)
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
COPY tests/evals/_shared/grade_workspace.py /tests/grade_workspace.py

RUN mkdir -p /workspace/commons/claims /workspace/commons/sources/raw /workspace/commons/_meta \
    /workspace/life/people /workspace/life/places /workspace/docs /workspace/plans

COPY tests/evals/sim-rent-notice-de/environment/seed/user.md /workspace/USER.md
COPY tests/evals/sim-rent-notice-de/environment/seed/me.md /workspace/life/people/me.md
COPY tests/evals/sim-rent-notice-de/environment/seed/home.md /workspace/life/places/home.md
RUN printf "Maya\nLindner\n" > /workspace/commons/_meta/keep-out.txt
