# syntax=docker/dockerfile:1
# [INTRANET-ONLY] The default viewer image, paperflow-viewer:local, exists only on the deployment machine (build it with paperflow-viewer/scripts/install-local.sh). Elsewhere pass --build-arg VIEWER_IMAGE=<a Paperflow Viewer image>.
#
# A static snapshot of this study: Paperflow Viewer builds the site and nginx serves it. It does not follow later edits; a new commit needs a new build.
#   docker build -t study-site . && docker run --rm -p 8080:80 study-site
ARG VIEWER_IMAGE=paperflow-viewer:local

FROM ${VIEWER_IMAGE} AS build
# The viewer cuts a data table in a paper's PDF after 40 rows and has no setting for it; this study has longer ones.
# The grep fails the build if the viewer changes that line, so the patch cannot silently stop applying.
USER root
RUN grep -q 'options.maxRows ?? 40' /app/src/typeset/paper.ts && sed -i 's/options.maxRows ?? 40/options.maxRows ?? 100/' /app/src/typeset/paper.ts
USER node
# The whole repository, .git included: the viewer asks Git about the study and its snapshots.
COPY --chown=node:node . /study
RUN OUT_DIR=/tmp/out entrypoint.sh build

FROM nginx:alpine
COPY --from=build /tmp/out /usr/share/nginx/html
EXPOSE 80
