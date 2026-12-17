import { useQuery, useQueryClient } from "@tanstack/react-query";
import { createContext, useContext, useState, type ReactNode } from "react";
import { api, setApiUser } from "../api/client";
import type { User, UserList } from "../api/types";
import { QueryState } from "../components/QueryState";

const STORAGE_KEY = "zoning-os.userId";
export const USERS_KEY = "users";

function readStoredUserId(): string | null {
  try {
    return localStorage.getItem(STORAGE_KEY);
  } catch {
    return null;
  }
}

function storeUserId(userId: string): void {
  try {
    localStorage.setItem(STORAGE_KEY, userId);
  } catch {
    // Only a convenience: without storage the choice lasts until reload.
  }
}

interface Session {
  user: User;
  users: User[];
  selectUser: (userId: string) => void;
}

const SessionContext = createContext<Session | null>(null);

export function SessionProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const [userId, setUserId] = useState(readStoredUserId);
  const usersQuery = useQuery({
    queryKey: [USERS_KEY],
    queryFn: () => api<UserList>("/users"),
  });

  const selectUser = (nextId: string) => {
    storeUserId(nextId);
    // Never show one user's history to the next.
    queryClient.removeQueries({ predicate: (query) => query.queryKey[0] !== USERS_KEY });
    setUserId(nextId);
  };

  return (
    <QueryState query={usersQuery}>
      {({ items: users }) => {
        const user = users.find((candidate) => candidate.id === userId) ?? users[0];
        if (!user) return <p role="alert">No users are seeded. Run make seed.</p>;
        setApiUser(user.id);
        return (
          <SessionContext.Provider key={user.id} value={{ user, users, selectUser }}>
            {children}
          </SessionContext.Provider>
        );
      }}
    </QueryState>
  );
}

export function useSession(): Session {
  const session = useContext(SessionContext);
  if (!session) throw new Error("useSession must be used inside SessionProvider");
  return session;
}
