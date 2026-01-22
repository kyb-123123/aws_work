FROM python:3.10-slim

# Install system dependencies for Oracle Instant Client
RUN apt-get update && apt-get install -y \
    libaio1t64 \
    libaio-dev \
    wget \
    unzip \
    default-mysql-client \
    && rm -rf /var/lib/apt/lists/* \
    && cd /usr/lib/x86_64-linux-gnu \
    && ln -s libaio.so.1t64 libaio.so.1

# Copy and install Oracle Instant Client from local (use full version for KO16MSWIN949 support)
COPY oracle11-client/instantclient-basic-linux.x64-11.2.0.4.0.zip /opt/oracle/
WORKDIR /opt/oracle
RUN unzip instantclient-basic-linux.x64-11.2.0.4.0.zip && \
    rm -f instantclient-basic-linux.x64-11.2.0.4.0.zip && \
    cd /opt/oracle/instantclient* && \
    rm -f *jdbc* *occi* *mysql* *README *jar uidrvci genezi adrci && \
    echo /opt/oracle/instantclient* > /etc/ld.so.conf.d/oracle-instantclient.conf && \
    ldconfig

# Set environment variables
ENV LD_LIBRARY_PATH=/opt/oracle/instantclient_11_2:$LD_LIBRARY_PATH
ENV PATH=/opt/oracle/instantclient_11_2:$PATH

# Set working directory
WORKDIR /app

# Copy requirements file
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

CMD ["bash"]
