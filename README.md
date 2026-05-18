This is a tiny zero-dependency HTTP server to help with using UniFi Dynamic DNS with Porkbun as a hosting provider.

The UniFi Dream Machine (UDM) provides builtin Dynamic DNS support using [inadyn](https://github.com/troglobit/inadyn), but this does not support Porkbun as a Dynamic DNS provider.[^1]

This is a small HTTP server which can be added as a custom inadyn DDNS provider in the UDM console.[^2] It accepts GET requests from inadyn with a URL-encoded `ip` and `host` parameter, and uses the Porkbun API to update the DNS record for that host with the new IP address. The `username` field should contain the Porkbun API key, and the `password` field should contain the Porkbun API secret.

# Caveats

-   Requires Python 3.9+ (but could probably be easily adapted to earlier versions by removing `removesuffix`)
-   Tested only with inadyn version 2.12.0, running on UDM 5.0.16 with Network 10.3.58. Unlikely to work with any UniFi Dynamic DNS that does not use inadyn.
-   Not security hardened at all. Intended to be run locally on a trusted network and exposed only to the UDM.

# Usage

1.  Enable API access for the domain you want to use, and generate an API key and secret key. See [documentation](https://kb.porkbun.com/article/190-getting-started-with-the-porkbun-api).
2.  Start the server by running `proxy.py --cert=<cert> --key=<key> [--port=<port>]`.
    -   This requires a SSL cert which is signed by a CA in the UDM's trust store. See Generating SSL Certificates below.
3.  Follow the [UniFi instructions](https://help.ui.com/hc/en-us/articles/9203184738583-UniFi-Gateway-Dynamic-DNS) to configure a new Dynamic DNS provider with the following settings:
    -   **Service**: custom
    -   **Hostname:** The domain (including subdomain) managed by Porkbun that you want to update, e.g. `myserver.example.com`
    -   **Username:** The Porkbun API key from step 1
    -   **Password:** The Porkbun secret key from step 1
    -   **Server:** The URL that this server is running on, with a GET request with `?ip=%i&host=%h` query params (see [inadyn Custom DDNS Providers](https://github.com/troglobit/inadyn#custom-ddns-providers))
        -   Example: `192.168.1.41:8282/update?ip=%i&host=%h`
4.  (optional) SSH into the UDM and run `/usr/sbin/inadyn -n -s -C -f /run/dns-eth4-inadyn.conf -1 -l debug --foreground --force` to force a DNS update to check that it's working. [^3]
    -   You can also inspect the configuration to see that it's been populated correctly. It should look something like this:

    ```conf
    custom 192.168.1.41:8282:1 {
      hostname = "myserver.example.com"
      username = "<Porkbun API key>"
      password = "<Porkbun secret key>"
      ddns-server = "192.168.1.41:8282"
      ddns-path = "/update?ip=%i&host=%h"
    }
    ```

## Generating SSL Certificates

inadyn uses only a HTTPS connection and expects an SSL cert which is signed by a CA in the UDM's
trust store.

You can either do this by creating your own CA certificate and installing it in the UDM's trust
store. Adding extra certs to the UDM is not supported by UniFi and may void your warranty or put you
at risk. To avoid this, you could obtain a real SSL cert from a public CA and use that, but this
server should NOT be publicly exposed. It is intended only for use on a trusted network local to the
UDM.

Here are the basic steps to get a SSL cert signed by your own private CA, and add it to the UDM's
trust store. You could also use something like [mkcert](https://github.com/FiloSottile/mkcert).
These commands have been tested with openssl 1.1.1w.

1.  Generate a new CA cert

    ```sh
    openssl req -x509 -new -nodes -newkey rsa:4096 -keyout rootCA.key -sha256 -days 3650 -out rootCA.crt -subj "/CN=localhost CA"
    ```

1.  Add the new CA to the UDM's trust store by copying `rootCA.crt` into `/usr/local/share/ca-certificates` on the UDM and running `update-ca-certificates`[^3]
2.  Generate new signed SSL certs for your server. inadyn doesn't check the expiry date, so we can use an expiry time 10 years in the future.

    ```sh
    openssl req -newkey rsa:4096 -nodes -keyout key.pem -subj '/CN=192.168.1.41' | openssl x509 -req -in - -CA rootCA.crt -CAkey rootCA.key -out cert.pem -days 3650
    ```


# Footnotes

[^1]: Porkbun support was added to inadyn in [v2.13.0](https://github.com/troglobit/inadyn/releases/tag/v2.13.0), but the support is nonfunctional ([issue #483](https://github.com/troglobit/inadyn/issues/483)). inadyn is no longer receiving updates, and UniFi firmware uses an older version anyway, so this is unlikely to be fixed within inadyn.

[^2]: Another option which is less setup but requires an extra service would be to sign up with a supported DDNS provider (there are several free options) and point it back to your Porkbun-hosted domain. Alternately, if you don't mind polling for IP changes, you could avoid the UDM issues entirely and run a DDNS client which supports Porkbun.

[^3]: SSH access to the UDM can void your warranty. Do this at your own risk.
