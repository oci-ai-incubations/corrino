from opensearchpy import OpenSearch
# from opensearch_dsl import Search

# host = 'localhost'
# port = 9200
# auth = ('admin', 'admin') # For testing only. Don't store credentials in code.
# ca_certs_path = '/full/path/to/root-ca.pem' # Provide a CA bundle if you use intermediate CAs with your root CA.
#
# # Create the client with SSL/TLS enabled, but hostname verification disabled.
# client = OpenSearch(
#     hosts = [{'host': host, 'port': port}],
#     http_compress = True, # enables gzip compression for request bodies
#     http_auth = auth,
#     use_ssl = True,
#     verify_certs = True,
#     ssl_assert_hostname = False,
#     ssl_show_warn = False,
#     ca_certs = ca_certs_path
# )

host = 'localhost'
port = 9200
# auth = ('admin', 'admin') # For testing only. Don't store credentials in code.
# ca_certs_path = '/full/path/to/root-ca.pem' # Provide a CA bundle if you use intermediate CAs with your root CA.
ca_certs_path = "/Users/carl_downs/work/dev/oracle/corrino/observability/certs.client/ca.crt.pem"


# Optional client certificates if you don't want to use HTTP basic authentication.
# client_cert_path = '/full/path/to/client.pem'
client_cert_path = "/Users/carl_downs/work/dev/oracle/corrino/observability/certs.client/tls.cert.pem"
# client_key_path = '/full/path/to/client-key.pem'
client_key_path = "/Users/carl_downs/work/dev/oracle/corrino/observability/certs.client/tls.key.pem"

# Create the client with SSL/TLS enabled, but hostname verification disabled.
client = OpenSearch(
    hosts = [{'host': host, 'port': port}],
    http_compress = True, # enables gzip compression for request bodies
    # http_auth = auth,
    client_cert = client_cert_path,
    client_key = client_key_path,
    use_ssl = True,
    verify_certs = True,
    ssl_assert_hostname = False,
    ssl_show_warn = True,
    ca_certs = ca_certs_path
)

index_name = 'python-test-index'
index_body = {
  'settings': {
    'index': {
      'number_of_shards': 4
    }
  }
}

# client.info()
response = client.indices.create(index_name, body=index_body)
print(response)
