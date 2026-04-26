FROM python:3.12-slim AS builder
#taken the image from docker hub and named this stage as builder 
WORKDIR /app
#here all commands will run /app
COPY requirements.txt .
#coupy the file to the given directory 
RUN pip install --user --no-cache-dir -r requirements.txt
#install this with user in /root/local 

FROM python:3.12-slim
#taken clean python imaged
RUN addgroup --system appgroup && adduser --system --ingroup appgroup appuser
#Creates a non-root user
WORKDIR /app
#stayting root directory
COPY --from=builder /root/.local /root/.local
#copying the required part from /root/.local (stage 1 image)
COPY . .
#copying all app code to container 
ENV PATH=/root/.local/bin:$PATH
USER appuser
#uses non root user 
EXPOSE 8000
#exposing this to 800 port 
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
