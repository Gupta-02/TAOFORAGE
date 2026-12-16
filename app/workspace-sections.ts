export const sections = [
 ['overview','Overview'], ['subnets','Subnet Explorer'], ['forgelab','ForgeLab'],
 ['assessments','Assessments'], ['findings','Vulnerabilities'], ['replay','Replay Engine'],
 ['impact','Impact Analysis'], ['verification','Fix Verification'], ['reports','Reports'],
 ['integrations','Integrations'], ['settings','Settings'],
 ['ticket-vault','Ticket Vault'],
 ['wallet-intelligence','Wallet Intelligence'],
] as const

export const workspacePath = (index: number) => '/workspace/' + sections[index][0]
