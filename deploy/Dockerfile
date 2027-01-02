# The online copy of Ukiwa Study: words, practice, lines read and kana, and the voice that says them.
# No screen, no reader, no translation.
FROM docker.io/library/python:3.13-slim AS dictionary
WORKDIR /build
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates
COPY tools/get_dictionary.sh tools/
RUN sh tools/get_dictionary.sh /build/dict
COPY ukiwa ukiwa
RUN python -m ukiwa.dictionary dict/jmdict.json dict/kanjidic.json /build/dictionary.sqlite

FROM docker.io/library/python:3.13-slim AS voice
WORKDIR /build
COPY models.py .
COPY ukiwa/__init__.py ukiwa/before.py ukiwa/config.py ukiwa/
RUN UKIWA_DATA=/voice python models.py speech

FROM docker.io/library/python:3.13-slim
RUN pip install --no-cache-dir fsrs==6.3.5 && useradd --uid 10001 app && mkdir /data && chown app /data
WORKDIR /app
COPY ukiwa ukiwa
COPY packaging/version.txt packaging/
COPY LICENSE ADDITIONAL-TERMS.md TRADEMARKS.md third_party/NOTICES.md third_party/jisho/LICENSE-APACHE-2.0.txt ./
COPY --from=voice /voice /app/voice
COPY --from=dictionary /build/dictionary.sqlite /app/dictionary.sqlite
ENV UKIWA_DATA=/data UKIWA_DICTIONARY=/app/dictionary.sqlite UKIWA_VOICE=/app/voice UKIWA_PROGRAM=/data/program UKIWA_PORT=8777 PYTHONUNBUFFERED=1
USER app
VOLUME /data
EXPOSE 8777
HEALTHCHECK CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8777/')"
CMD ["python", "-m", "ukiwa", "host"]
