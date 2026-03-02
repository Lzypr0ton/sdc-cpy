import { useState } from "react";

export default function Trainings() {
  const [trainings, setTrainings] = useState([]);

  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-4">Training Management</h1>

      <div className="bg-white shadow rounded p-4">
        <p className="text-gray-600">List of Trainings will appear here.</p>
      </div>
    </div>
  );
}
