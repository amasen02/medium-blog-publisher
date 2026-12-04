# medium-blog-publisher has zero runtime dependencies, so a single slim stage is
# enough — there is nothing to compile and nothing to prune between stages.
FROM python:3.14-slim

RUN useradd --create-home --uid 10001 publisher
WORKDIR /app

COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install --no-cache-dir --no-deps .

COPY content ./content

USER publisher
ENTRYPOINT ["python", "-m", "medium_publisher"]
CMD ["--help"]
