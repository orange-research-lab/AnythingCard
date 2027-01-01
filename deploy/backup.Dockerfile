FROM postgres:16-alpine
RUN apk add --no-cache python3 age rclone curl openssh-client rsync
COPY backup_worker.py /worker.py
ENTRYPOINT ["python3", "-u", "/worker.py"]
CMD ["schedule"]
