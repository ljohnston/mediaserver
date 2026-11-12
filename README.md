# TODO:

  - Address all ansible deprecation warnings.
  - Install python both local and remote (and setup/use a venv?). Might want
    to look into a new tool called "uv" for this.

# mediaserver

Ansible project to configure my media server.

My media server is pretty much based on these links (started with the 2016
link, the second link came along after I'd already gotten something built):

    * https://www.linuxserver.io/2016/02/02/the-perfect-media-server-2016/
    * https://www.linuxserver.io/2017/06/24/the-perfect-media-server-2017/

This ansible config inspired by the following repository from the author of
both of the above links:

    * https://github.com/IronicBadger/ansible

## Manual Config

Not everything can be configured via ansible or other automation. Do these
manually:

- UPS-related BIOS configuration

  The BIOS needs to be configured to boot up when AC power is detected. In the
  event of a power outage, the UPS will tell the server to shutdown. If we
  don't update the BIOS, once the power grid is restored, we'd have to go
  physically push the power button to get the server back up.

  - Gracefully shutdown the mediaserver and reboot. 
  - Press F2 during power on to enter the BIOS (UEFI) setup screen.
  - Press F6 to enter Advanced Mode.
  - Go to the "Advanced" tab.
  - Select "Chipset Configuration".
  - Select "Restore on AC/Power Loss".
  - Set it to "Power On".
  - Go to the "Exit" tab and save and exit.

## Prerequisites

- ansible
- terraform
- ansible galaxy roles

  This project uses roles from ansible galaxy that need to be installed prior
  to running any ansible configuration commands:

    $ ansible-galaxy install --role-file requirements.yml --roles-path roles.galaxy

## Ansible 

The ansible config supports two mediaserver environments, 'dev' and 'prd'. The
dev environment exists in Oracle Cloud Infrastructure and the project includes
terraform configuration to manage the dev infrastructure.

The ansible configuration uses ansible-vault to manage secrets.

## Make

The project includes a Makefile to manage all of the infrastructure creation
and configuration tasks and more. To get a full list of supported targets run:

    $ make

Some important targets:

  - `dev-infra`: Run the terraform to build the dev infrastructure in OCI.

  - `dev-config`: Apply ansible configuration to the dev mediaserver running
    in OCI.

  - `dev-test`: Run some tests to validate the mediaserver configuration in
    dev.

  - `dev`: Run all of the above `dev-...` tasks in order.

  - `dev-destroy`: Run the terraform to destroy the dev infrastructure running
    in OCI.

  - `prd-config`: Apply ansible configuration to the prd mediaserver.

  - `prd-test`: Run some tests to validate the mediaserver configuration in
    prd.

  - `prd`: Run the above `prd-...` tasks in order.

  - `macbook-config`: There is ansible configuration for a local macbook to
    automate local mounts of mediaserver data directory.

Any of the above `...-config` targets run ansible configurations. The Makefile
supports injection of ansible arguments via the `ANSIBLE_ARGS` environment
variable. For example:

    $ ANSIBLE_ARGS='-v' make dev-config
    $ ANSIBLE_ARGS='--tags=mediaserver_test' make dev-config
    $ ANSIBLE_ARGS='-v --tags=mediaserver_test' make dev-config
    $ ANSIBLE_ARGS='--check' make prd-config

## iTunes

All of the music media on the mediaserver is managed via iTunes. The iTunes
library location on my local macbook is configured to live on the mediaserver
(this is why the macbook ansible config for local mediaserver mounts is
important). To add new music to the prd mediaserver, simply import it into
iTunes.

**NOTE**: I'm not sure if the following is still relevant to the new Apple Music
app.

Note that iTunes can be a pain in the ass when it comes to how it manages
libraries and such. It's possible that it can get out of sync with the
filesystem. We can audit things via the following:

  - Export albums from iTunes Library XML file
    ```
    $ grep '>Album<' iTunes\ Library.xml \
        |sed 's/.*<string>\(.*\)<\/string>/\1/g' \
        |sort -u >albums_xml
    ``````

  - Export albums from iTunes directory
    ```
    $ find iTunes\ Media/Music/ -type f -name '*.m4a' \
        |sed -r 's|/[^/]+$||' \
        |awk -F "/" '{print $NF}' \
        |sort -u >albums_fs
    ```

  - Inspect/diff the two files created above.
