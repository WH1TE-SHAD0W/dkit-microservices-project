FROM python:3.12.0

WORKDIR /root
RUN pip install --upgrade pip
COPY ./auth-svc/requirements.txt requirements.txt
RUN pip install -r requirements.txt
#COPY ./resources /root/app/templates/layout.html.j2
#COPY --link ./resources /root/app/templates/layout.html.j2
CMD ["python", "app/auth-svc.py"]