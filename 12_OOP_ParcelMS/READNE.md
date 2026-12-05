# Parcel Locker Management System

A simple, object-oriented Python application simulating a parcel locker system (like InPost). This project demonstrates core OOP principles such as **composition**, **encapsulation**, and **type hinting**.

## Features

* **Package Representation:** Models packages with specific sizes (`S`, `M`, `L`) and tracking numbers using Python's `@dataclass`.
* **Locker Management:** Tracks individual locker availability, stores packages, and generates secure 4-digit pickup codes upon insertion.
* **Parcel Locker Operations:** Automatically finds an available locker matching the package size and handles parcel retrieval via pickup codes.

## Project Structure

* `Package`: A data class holding package attributes (`size`, `tracking_number`).
* `Locker`: Represents a single compartment. Manages its own state (`_package`, `_pickup_code`) and enforces encapsulation.
* `ParcelLocker`: The main controller class that holds a collection of `Locker` objects (composition) and delegates insertion and retrieval tasks to them.

## Requirements

* Python 3.9+ (uses standard library modules only: `dataclasses`, `typing`, `random`).

## Usage

Run the script directly to see a basic simulation of inserting and retrieving a package:

```bash
python main.py
```

### Code Example

```python
# Initialize lockers and the parcel locker machine
lockers = [Locker("S"), Locker("M"), Locker("L")]
parcel_locker = ParcelLocker(lockers)

# Insert a package
package = Package(size="M", tracking_number="PL12345")
pickup_code = parcel_locker.insert_package(package)

# Retrieve the package using the generated code
retrieved_package = parcel_locker.receive_parcel_by_code(pickup_code)
```
