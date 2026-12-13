# JavaScript Async Programming: A Practical Starter Guide

This guide covers how JavaScript handles work that finishes later, such as loading data from a server. It focuses on Promises, async and await, error handling, and running independent tasks together.

## 1. Why asynchronous code is useful

A network request may take much longer than a calculation in memory. JavaScript can start that request and continue handling other work while it waits. When the request finishes, the program handles the result.

Asynchronous operations commonly include:

- Fetching data over a network
- Reading or writing files in environments that support file APIs
- Timers
- Database queries

An asynchronous operation often gives the program a Promise that will eventually be fulfilled with a value or rejected with an error.

## 2. Promises

A Promise represents the eventual result of an asynchronous operation. It has one of three states:

- **Pending:** the operation has not finished.
- **Fulfilled:** the operation finished successfully and has a result.
- **Rejected:** the operation failed and has a reason, usually an error.

Use .then() to handle a fulfilled result and .catch() to handle a rejection:

    fetch("/api/profile")
      .then((response) => response.json())
      .then((profile) => {
        console.log(profile.name);
      })
      .catch((error) => {
        console.error("Could not load profile:", error);
      });

Each .then() callback can return a value or another Promise. Returning a Promise lets the next step wait for that operation. A rejection can be handled by a later .catch().

## 3. Async functions and await

An async function always returns a Promise. Inside an async function, await pauses that function until a Promise settles, then produces its fulfilled value. It does not block the entire JavaScript program.

The following example is equivalent in purpose to a Promise chain:

    async function loadProfile() {
      const response = await fetch("/api/profile");
      const profile = await response.json();
      return profile;
    }

    loadProfile()
      .then((profile) => console.log(profile.name))
      .catch((error) => console.error("Could not load profile:", error));

await can be used inside an async function. In modern JavaScript environments, it can also be used at the top level of an ES module.

## 4. Handling failures with try and catch

When an awaited Promise rejects, await throws the rejection reason. A try/catch block can handle it:

    async function loadProfile() {
      try {
        const response = await fetch("/api/profile");

        if (!response.ok) {
          throw new Error("HTTP error: " + response.status);
        }

        return await response.json();
      } catch (error) {
        console.error("Could not load profile:", error);
        throw error;
      }
    }

This example checks response.ok because fetch() normally fulfills even when the server returns an HTTP error status such as 404 or 500. fetch() generally rejects for a network-level failure, such as a connection problem. Parsing the response with response.json() is also asynchronous and can fail if the body is not valid JSON.

If a function catches an error and does not rethrow it or return a fallback value, callers may receive undefined or another fallback instead of learning that the operation failed. Choose that behavior deliberately.

## 5. Run independent operations together

If two operations do not depend on each other's results, awaiting them one at a time can make the total wait longer:

    const user = await loadUser();
    const settings = await loadSettings();

They can be started together with Promise.all():

    const [user, settings] = await Promise.all([
      loadUser(),
      loadSettings(),
    ]);

Promise.all() fulfills when every input Promise fulfills. It rejects as soon as one input Promise rejects. It does not automatically cancel the other operations that are already running.

Use sequential await when the next operation needs the previous result. Use Promise.all() when operations are independent and all results are needed.

## 6. Common mistakes

### Forgetting to await or return a Promise

If a function starts an asynchronous operation but neither awaits nor returns its Promise, the caller may finish before the operation does and may not receive its failure.

    async function getProfile() {
      return fetch("/api/profile"); // Caller receives the Promise.
    }

Returning the Promise is valid. If the function needs to inspect the response first, use await and then return the desired value.

### Treating every HTTP response as a rejected Promise

A 404 or 500 response does not usually make fetch() reject. Check response.ok or response.status when HTTP success matters.

### Using Promise.all for dependent work

Do not start a second operation with Promise.all() if it needs a result that only the first operation can provide. Await the first result, then start the second operation.

### Swallowing errors accidentally

An empty catch hides failures and makes debugging difficult. Log, rethrow, or return a clearly documented fallback.

## 7. A simple decision guide

- Use async/await when it makes a sequence of asynchronous steps easier to read.
- Use try/catch around awaited work when the function needs to handle failures.
- Use Promise.all() for independent operations when every result is needed.
- Check response.ok when using fetch() and HTTP error statuses should count as failures.
- Keep error handling near the layer that can make a useful decision about the failure.

## Key terms

- **Asynchronous operation:** work that may finish after the current code continues.
- **Promise:** an object representing the eventual success or failure of asynchronous work.
- **Fulfilled:** a Promise completed successfully.
- **Rejected:** a Promise completed with a failure.
- **async function:** a function that returns a Promise.
- **await:** syntax for waiting for a Promise's result inside an async context.
- **HTTP status:** a number returned by a server, such as 200, 404, or 500.

