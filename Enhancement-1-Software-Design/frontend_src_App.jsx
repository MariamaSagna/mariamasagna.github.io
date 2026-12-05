/* 
 * Name: Mariama Sagna
 * Course: CS-499 Computer Science Capstone
 * Description: React frontend for the Grazioso Salvare dashboard. 
 * This file handles the UI and fetches filtered animal data from the Express backend.
 */

// Import React hooks for managing component state and side effects (API calls)
import React, { useState, useEffect } from 'react';
import './App.css';

function App() {
    // State to store the array of animal records returned from the backend API
    const [animals, setAnimals] = useState([]);

    // State to track the user's current rescue profile selection ('Reset' shows all records)
    const [filter, setFilter] = useState('Reset');

    // Side effect hook: runs on initial page load and re-runs whenever the 'filter' state changes
    useEffect(() => {
        // Define an async helper function inside useEffect to fetch filtered data cleanly
        const getAnimals = async () => {
            try {
                // Send a GET request to the Express API with the selected filter as a query parameter
                const res = await fetch(`http://localhost:5000/api/animals?type=${filter}`);

                // Parse the JSON response body into a JavaScript array
                const data = await res.json();
                
                // Update component state, which triggers React to re-render the table with new data
                setAnimals(data);
            } catch (error) {
                // Log any network or server connection errors to the browser console
                console.log("Error fetching animal data from server: ", error);
            }
        };

        // Invoke the async fetch function
        getAnimals();
    }, [filter]); // Dependency array ensures the API is only called when 'filter' updates

    return (
        <div className="App">
            {/* Dashboard header and developer attribution */}
            <h1>Grazioso Salvare Emergency Rescue</h1>
            <h2>Developed by: Mariama Sagna</h2>

            {/* Controlled dropdown menu that updates the 'filter' state on user selection */}
            <div style={{ marginBottom: '20px' }}>
                <label>Filter Target Rescue Profiles: </label>
                <select value={filter} onChange={(e) => setFilter(e.target.value)}>
                    <option value="Reset">Reset (Show All Unfiltered)</option>
                    <option value="Water">Water Rescue</option>
                    <option value="Mountain">Mountain Rescue</option>
                </select>
            </div>

            {/* Responsive data table displaying the filtered Austin Animal Center records */}
            <table border="1" cellPadding="8" style={{ margin: '0 auto', borderCollapse: 'collapse' }}>
                <thead>
                    <tr>
                        <th>ID</th>
                        <th>Name</th>
                        <th>Breed</th>
                        <th>Animal Type</th>
                        <th>Age (Weeks)</th>
                    </tr>
                </thead>
                <tbody>
                    {/* Iterate over the animals array and render one table row per record */}
                    {animals.map((animal) => (
                        // Use unique animal_id as the React key to optimize list rendering
                        <tr key={animal.animal_id}>
                            <td>{animal.animal_id}</td>
                            {/* Display 'Unknown' as a fallback if the shelter record has no name */}
                            <td>{animal.name ? animal.name : 'Unknown'}</td>
                            <td>{animal.breed}</td>
                            <td>{animal.animal_type}</td>
                            <td>{animal.age_upon_outcome_in_weeks}</td>
                        </tr>
                    ))}
                </tbody>
            </table>
        </div>
    );
}

// Export the App component as the default export for index.js to mount to the DOM
export default App;