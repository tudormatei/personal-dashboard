import { BrowserRouter, Routes, Route } from "react-router-dom";
import AppLayout from "./layout/AppLayout";
import Alert from "./components/Alert/Alert";
import type { JSX } from "react";
import Upload from "./pages/Upload/Upload";
import Weight from "./pages/Weight/Weight";
import Macros from "./pages/Macros/Macros";
import Workouts from "./pages/Workouts/Workouts";
import Investments from "./pages/Investments/Investments";
import Home from "./pages/Home/Home";
import Wallet from "./pages/Wallet/Wallet";
import Categories from "./pages/Wallet/Categories/Categories";
import Mastery from "./pages/Mastery/Mastery";
import Salary from "./pages/Salary/Salary";
import SalaryMonth from "./pages/Salary/SalaryMonth";

const App = (): JSX.Element => {
  return (
    <BrowserRouter>
      <AppLayout>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/upload" element={<Upload />} />
          <Route path="/weight" element={<Weight />} />
          <Route path="/macros" element={<Macros />} />
          <Route path="/workouts" element={<Workouts />} />
          <Route path="/investments" element={<Investments />} />
          <Route path="/wallet" element={<Wallet />} />
          <Route path="/wallet/categories" element={<Categories />} />
          <Route path="/salary" element={<SalaryMonth />} />
          <Route path="/salary/months" element={<Salary />} />
          <Route path="/salary/:monthId" element={<SalaryMonth />} />
          <Route path="/mastery" element={<Mastery />} />
          <Route
            path="*"
            element={<Alert text="This page does not exist" type="info" />}
          />
        </Routes>
      </AppLayout>
    </BrowserRouter>
  );
};

export default App;
