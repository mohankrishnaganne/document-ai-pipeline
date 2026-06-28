FROM public.ecr.aws/lambda/python:3.12

RUN dnf install -y gcc gcc-c++ make && dnf clean all

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir \
        numpy==1.26.4 \
        scipy==1.12.0 \
        scikit-learn==1.4.2 && \
    pip install --no-cache-dir -r requirements.txt

ENV HF_HOME=/var/task/models
ENV TRANSFORMERS_CACHE=/var/task/models
ENV SENTENCE_TRANSFORMERS_HOME=/var/task/models/sentence_transformers

COPY src/ ./src/
COPY config.py .
COPY cache_models.py .

RUN python cache_models.py

CMD ["src.storage.lambda_handler.handler"]