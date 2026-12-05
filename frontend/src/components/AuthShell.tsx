import type { ReactNode } from "react";
import { Icon, Logo } from "./ui";

// The two-column frame used by Login, Forgot password and Reset password.
export default function AuthShell({ children }: { children: ReactNode }) {
  return (
    <div className="auth">
      <section className="auth-hero">
        <div className="brand"><Logo /><div><strong>RetailShield AI</strong><span>Enterprise retail platform</span></div></div>
        <div>
          <h2>One secure system for every branch.</h2>
          <p>Inventory, stock transfers and procurement for Lahore, Karachi and Islamabad, with security built in.</p>
          <ul>
            <li><span><Icon name="building" size={16} /></span> Branch data kept strictly separate</li>
            <li><span><Icon name="lock" size={16} /></span> Hashed passwords, lockout after 5 failed logins</li>
            <li><span><Icon name="log" size={16} /></span> Tamper-proof audit log of every action</li>
            <li><span><Icon name="database" size={16} /></span> Daily backups with checksum-verified restore</li>
          </ul>
        </div>
        <small style={{ color: "#64748b" }}>Enterprise Systems semester project · dummy data only</small>
      </section>
      <section className="auth-panel">
        <div className="auth-card">{children}</div>
      </section>
    </div>
  );
}
