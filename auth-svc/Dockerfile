FROM python:3.12.0

WORKDIR /root
RUN pip install --upgrade pip
COPY ./auth-svc/requirements.txt requirements.txt
COPY ../resources/layout.html.j2 /root/app/templates/
RUN pip install -r requirements.txt

CMD ["python", "app/auth-svc.py"]