import { NavLink } from "react-router-dom";
import { useSession } from "../session/SessionContext";
import styles from "./Header.module.css";

export function Header() {
  const { user, users, selectUser } = useSession();
  return (
    <>
      <p className={styles.banner}>Local development only: login is simulated.</p>
      <header className={styles.header}>
        <span className={styles.brand}>zoning-os</span>
        <nav className={styles.nav} aria-label="Main">
          <NavLink to="/ask">Ask</NavLink>
          <NavLink to="/search">Search</NavLink>
          <NavLink to="/library">Library</NavLink>
          <NavLink to="/history">History</NavLink>
          {user.role === "admin" && <NavLink to="/admin/ingestion">Ingestion</NavLink>}
        </nav>
        <label>
          Signed in as{" "}
          <select value={user.id} onChange={(event) => selectUser(event.target.value)}>
            {users.map((option) => (
              <option key={option.id} value={option.id}>
                {option.name} ({option.role})
              </option>
            ))}
          </select>
        </label>
      </header>
    </>
  );
}
