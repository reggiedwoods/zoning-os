import { Navigate, Route, Routes } from "react-router-dom";
import { Header } from "./components/Header";
import { IngestionPage } from "./features/admin/IngestionPage";
import { AskPage } from "./features/ask/AskPage";
import { HistoryDetailPage } from "./features/history/HistoryDetailPage";
import { HistoryPage } from "./features/history/HistoryPage";
import { CorpusPage } from "./features/library/CorpusPage";
import { LibraryPage } from "./features/library/LibraryPage";
import { PageViewer } from "./features/library/PageViewer";
import { SearchPage } from "./features/search/SearchPage";
import { useSession } from "./session/SessionContext";
import styles from "./App.module.css";

export function App() {
  const { user } = useSession();
  return (
    <>
      <Header />
      <div className={styles.content}>
        <Routes>
          <Route path="/" element={<Navigate to="/ask" replace />} />
          <Route path="/ask" element={<AskPage />} />
          <Route path="/search" element={<SearchPage />} />
          <Route path="/library" element={<LibraryPage />} />
          <Route path="/library/:corpus" element={<CorpusPage />} />
          <Route path="/documents/:documentId/pages/:page" element={<PageViewer />} />
          <Route path="/history" element={<HistoryPage />} />
          <Route path="/history/:questionId" element={<HistoryDetailPage />} />
          {user.role === "admin" && (
            <Route path="/admin/ingestion" element={<IngestionPage />} />
          )}
          <Route path="*" element={<p role="alert">Page not found.</p>} />
        </Routes>
      </div>
    </>
  );
}
