let allBooks = []

document.addEventListener("DOMContentLoaded", function(){

    // Only load books if bookGrid exists
    if (document.getElementById("bookGrid")) {
        loadBooks();
    }

    // Only load recommendations if recommendationGrid exists
    if (document.getElementById("recommendationGrid")) {
        loadRecommendations();
    }

    // Only attach search if searchInput exists
    const searchInput = document.getElementById("searchInput");

    if (searchInput) {
        searchInput.addEventListener("input", function(){

            const searchValue = this.value.toLowerCase();

            const filteredBooks = allBooks.filter(book =>
                book.title.toLowerCase().includes(searchValue) ||
                book.author.toLowerCase().includes(searchValue) ||
                book.category.toLowerCase().includes(searchValue)
            );

            displayBooks(filteredBooks);
        });
    }

});

function loadBooks(){
    fetch('/api/books')
    .then(response => response.json())
    .then(data =>{
        allBooks = data;
        displayBooks(allBooks);
    })
    .catch(error =>{
        console.log("error",error)
});
}

    // fetch('/api/books')
    // .then(response => response.json())
    // .then(data =>{
// function displayBooks(books){

//     const grid = document.getElementById("bookGrid");
//     grid.innerHTML = "";

//     // 📊 Update Stats
//     document.getElementById("totalBooks").innerText = books.length;

//     const categories = new Set(books.map(b => b.category));
//     document.getElementById("totalCategories").innerText = categories.size;

//     books.forEach(book => {

//         const card = document.createElement("div");
//         card.classList.add("book-card");

//         card.innerHTML = `
//             <h4>${book.title}</h4>
//             <p>${book.author}</p>
//             <p><strong>${book.category}</strong></p>
//             <div class="card-buttons">
//                 <button class="edit-btn">Edit</button>
//                 <button class="delete-btn">Delete</button>
//             </div>
//         `;

//         // ✏️ EDIT
//         card.querySelector(".edit-btn").addEventListener("click", function(){

//             const newtitle = prompt("Enter new title:", book.title);
//             const newauthor = prompt("Enter new author:", book.author);
//             const newcategory = prompt("Enter new category:", book.category);

//             if(newtitle && newauthor && newcategory){

//                 fetch(`/api/update_book/${book.id}`,{
//                     method: 'PUT',
//                     headers: {
//                         "Content-Type":"application/json"
//                     },
//                     body: JSON.stringify({
//                         title: newtitle,
//                         author: newauthor,
//                         category: newcategory
//                     })
//                 })
//                 .then(response => response.json())
//                 .then(() => {

//                     allBooks = allBooks.map(b =>
//                         b.id === book.id
//                             ? {...b, title:newtitle, author:newauthor, category:newcategory}
//                             : b
//                     );

//                     displayBooks(allBooks);
//                 });
//             }
//         });

//         // 🗑 DELETE
//         card.querySelector(".delete-btn").addEventListener("click", function(){

//             fetch(`/api/delete_book/${book.id}`,{
//                 method: "DELETE"
//             })
//             .then(response => response.json())
//             .then(() => {

//                 allBooks = allBooks.filter(b => b.id !== book.id);
//                 displayBooks(allBooks);
//             });
//         });

//         grid.appendChild(card);
//     });

    
// }

function displayBooks(books){

    const grid = document.getElementById("bookGrid");
    grid.innerHTML = "";

    document.getElementById("totalBooks").innerText = books.length;

    const categories = new Set(books.map(b => b.category));
    document.getElementById("totalCategories").innerText = categories.size;

    books.forEach(book => {

        const card = document.createElement("div");
        card.classList.add("book-card");

card.innerHTML = `
    <h4>${book.title}</h4>
    <p>${book.author}</p>
    <p><strong>${book.category}</strong></p>

    <a href="${book.preview}" target="_blank" class = "preview-btn">Preview</a>

    <label>Rate:</label>
    <select class="rate-select">
        <option value="">Select</option>
        <option value="1">1 ⭐</option>
        <option value="2">2 ⭐</option>
        <option value="3">3 ⭐</option>
        <option value="4">4 ⭐</option>
        <option value="5">5 ⭐</option>
    </select>
`;  

        const select = card.querySelector(".rate-select");

        if (book.rating) {
            select.value = book.rating;
        }

        // ⭐ RATE
        card.querySelector(".rate-select").addEventListener("change", function(){

            const rating = this.value;
            if(!rating) return;

            fetch('/api/rate_book', {
                method: 'POST',
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    book_id: book.id,
                    rating: parseInt(rating)
                })
            })
            .then(res => res.json())
            .then(() => {
                loadRecommendations();  // Refresh recommendations
            });
        });


        // // ✏ EDIT
        // card.querySelector(".edit-btn").addEventListener("click", function(){

        //     const newtitle = prompt("Enter new title:", book.title);
        //     const newauthor = prompt("Enter new author:", book.author);
        //     const newcategory = prompt("Enter new category:", book.category);

        //     if(newtitle && newauthor && newcategory){

        //         fetch(`/api/update_book/${book.id}`,{
        //             method: 'PUT',
        //             headers: { "Content-Type":"application/json" },
        //             body: JSON.stringify({
        //                 title: newtitle,
        //                 author: newauthor,
        //                 category: newcategory
        //             })
        //         })
        //         .then(response => response.json())
        //         .then(() => {

        //             allBooks = allBooks.map(b =>
        //                 b.id === book.id
        //                     ? {...b, title:newtitle, author:newauthor, category:newcategory}
        //                     : b
        //             );

        //             displayBooks(allBooks);
        //             loadRecommendations();
        //         });
        //     }
        // });


        // 🗑 DELETE
        // card.querySelector(".delete-btn").addEventListener("click", function(){

        //     fetch(`/api/delete_book/${book.id}`,{
        //         method: "DELETE"
        //     })
        //     .then(response => response.json())
        //     .then(() => {

        //         allBooks = allBooks.filter(b => b.id !== book.id);
        //         displayBooks(allBooks);
        //         loadRecommendations();
        //     });
        // });

        grid.appendChild(card);
    });
}

function loadRecommendations() {

    fetch('/api/recommendations')
        .then(response => response.json())
        .then(data => {

            const grid = document.getElementById("recommendationGrid");
            grid.innerHTML = "";

            data.forEach(book => {

                const card = document.createElement("div");
                card.classList.add("book-card");

                card.innerHTML = `
                    <h4>${book.title}</h4>
                    <p>${book.author}</p>
                    <p><strong>${book.category}</strong></p>
                `;

                grid.appendChild(card);
            });

        })
        .catch(error => {
            console.log("Error loading recommendations:", error);
        });
}



