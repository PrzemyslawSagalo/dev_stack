# Linux Cryptography, Networking & Filesystem Tools

Operational cheat sheet for SSH key generation, binary MD5 digests, CIDR calculations, directory trees, and `sed`.

## Cryptography & Key Management

### Ed25519 SSH Keypair Generation

Generate an Ed25519 SSH keypair with an explicit comment and output path:

```bash
ssh-keygen -t ed25519 -C "<email>" -f /path/to/ed25519_key
```

### Binary MD5 Digest (Base64 Encoded)

Calculate the Base64-encoded binary MD5 digest of a file (commonly required for S3 `Content-MD5` integrity headers):

```bash
openssl dgst -md5 -binary filename.tar.gz | openssl base64
```

## Networking & Filesystem Tools

### CIDR Subnet Calculation (`ipcalc`)

Calculate network boundaries, broadcast addresses, and usable host counts from CIDR notation:

```bash
ipcalc 192.168.1.0/24
```

### Directory Tree Visualization (`tree`)

```bash
# Display 2 levels deep including hidden entries
tree -L 2 -a

# Exclude VCS and dependency/cache directories
tree -I ".git|node_modules|__pycache__|.venv"
```

### Stream Editing (`sed`)

```bash
# In-place regex substitution
sed -i 's/search_pattern/replacement_text/g' path/to/file.txt
```
