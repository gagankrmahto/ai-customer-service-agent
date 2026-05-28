"""Red Hat Inc. customer support demo seed data for KB and tickets."""

REDHAT_KB_SAMPLES = [
    (
        "RHEL Subscription and Registration",
        "Red Hat Enterprise Linux (RHEL) subscriptions are tied to your Red Hat account. "
        "Register a system with subscription-manager register --org <org-id> --activationkey <key>. "
        "Activation keys are created in the Red Hat Customer Portal under Subscriptions. "
        "Standard support includes access to updates, knowledgebase articles, and web support "
        "Mon–Fri. Premium and Premium Plus add phone support and faster response targets.",
        "RHEL",
        "rhel subscription registration activation-key subscription-manager support",
    ),
    (
        "OpenShift Cluster Support",
        "For OpenShift Container Platform on managed or self-managed clusters, support cases "
        "are opened in the Customer Portal with the cluster ID and must-gather archive attached. "
        "Common issues include router/ingress TLS failures, image pull errors from registry.redhat.io, "
        "and node NotReady states. Check oc get nodes and oc adm inspect for diagnostics. "
        "Internal STC AI Gemini API access uses the APIcast gateway; use your issued Bearer token, not a personal Google API key.",
        "OpenShift",
        "openshift cluster must-gather ingress registry api apicast",
    ),
    (
        "Ansible Automation Platform Licensing",
        "Ansible Automation Platform (AAP) uses subscription manifests applied to the controller. "
        "Manifests are downloaded from access.redhat.com under Subscriptions. A manifest mismatch "
        "shows as 'license count exceeded' or 'subscription expired'. Renew before expiry to avoid "
        "job template failures. Controller version 2.4+ requires matching automation hub and EDA "
        "subscriptions when those components are deployed.",
        "Ansible",
        "ansible aap controller manifest license subscription automation-hub",
    ),
    (
        "Customer Portal and Account Access",
        "Manage subscriptions, download software, and open support cases at https://access.redhat.com. "
        "Use your corporate SSO (Red Hat login). If login fails, verify your account is linked to "
        "the correct organization and that MFA is configured. Password reset is via the Red Hat login "
        "page. For org admin tasks (adding users, assigning roles), you need Organization Administrator role.",
        "Account",
        "access.redhat.com portal sso login mfa organization administrator",
    ),
    (
        "Red Hat Satellite and Patching",
        "Red Hat Satellite is used for lifecycle management: content views, composite views, and "
        "activation keys for patch channels. Systems must be registered to Satellite, not directly "
        "to the CDN, when Satellite is your patch source. Certificate expiration on Satellite "
        "capsules breaks content sync—renew the katello certificate before expiry using satellite-installer.",
        "Satellite",
        "satellite patching content-view capsule certificate katello",
    ),
    (
        "Support Severity and Escalation",
        "Severity 1 (urgent): production down or severe security incident—phone support for Premium subscribers. "
        "Severity 2: production impaired. Severity 3: production non-critical issue. Severity 4: question or enhancement. "
        "To escalate, update the case in the portal and select 'Request management escalation' after Sev1 criteria are met. "
        "Provide business impact, number of users affected, and recent changes.",
        "Support Process",
        "sev1 sev2 escalation severity production outage premium support",
    ),
    (
        "Internal STC AI Gemini Gateway",
        "The internal Gemini model is exposed via APIcast at the production OpenShift route "
        "(gemini--apicast-production.apps.int.stc.ai.prod.us-east-1.aws.paas.redhat.com). "
        "Authenticate with Authorization: Bearer <user_key> and call POST /v1beta/openai/chat/completions "
        "with model gemini-2.0-flash or gemini-2.5-pro. Corporate TLS certificates must be trusted "
        "(Keychain on macOS with truststore). 403 errors indicate an invalid or expired user key.",
        "STC AI",
        "gemini apicast bearer stc ai openshift internal api user_key",
    ),
    (
        "RHEL Common Troubleshooting",
        "For boot failures, use rescue mode from installation media. For networking, check "
        "nmcli connection show and /var/log/messages. For full disks on /var, run journalctl --vacuum-size=500M "
        "and package-cleanup. Kdump configuration helps with kernel crashes—ensure crashkernel=auto in grub "
        "and chkconfig kdump on. Attach sosreport output when opening a support case.",
        "RHEL",
        "rhel troubleshooting sosreport kdump rescue nmcli disk space",
    ),
]

REDHAT_TICKET_SAMPLES = [
    (
        "Maria Chen",
        "maria.chen@acme.corp",
        "RHEL 9 system will not register to subscription",
        "Server rhel-prod-042 returns 'Invalid credentials' when running subscription-manager register. "
        "Activation key AK-RHEL-PROD was rotated last week. Org ID 1234567.",
        "high",
        "open",
    ),
    (
        "James Okonkwo",
        "j.okonkwo@partner.example.com",
        "OpenShift router TLS certificate expired",
        "Ingress controller on cluster prod-ocp-01 shows x509 certificate expired. "
        "Customers cannot reach apps on *.apps.cluster.example.com since 06:00 UTC.",
        "urgent",
        "open",
    ),
    (
        "Priya Sharma",
        "priya.sharma@globalbank.com",
        "AAP license manifest renewal",
        "Controller shows 12 days until subscription expiry. Need help applying new manifest "
        "without downtime to running job templates.",
        "medium",
        "in_progress",
    ),
    (
        "Alex Rivera",
        "alex.rivera@startup.io",
        "Cannot log in to access.redhat.com",
        "SSO redirect loop after corporate IdP change. Was working until Monday. "
        "Tried incognito and different browser.",
        "medium",
        "open",
    ),
    (
        "Dana Kim",
        "dana.kim@enterprise.com",
        "Satellite capsule sync failing",
        "Capsule cap-02.rdu2.example.com sync failed with Pulp 403. Resolved last month—closed for reference.",
        "low",
        "closed",
    ),
]
