from dataclasses import dataclass
from typing import Optional
import random

@dataclass
class Package:
    size: str
    tracking_number: str        

class Locker:
    def __init__(self, size: str):
        self.size=size        
        self._package: Optional[Package]=None
        self._pickup_code: Optional[int]=None

    def is_empty(self) -> bool:
        return self._package is None

    def put_package(self, package: Package) -> int:
        if not self.is_empty():
            raise ValueError("Locker not empty!")

        self._package=package
        self._pickup_code=random.randint(1000,9999)
        return self._pickup_code

    def take_package(self,code: int) -> Optional[Package]:
        if self._pickup_code==code and self._package is not None:
            package=self._package
            self._package=None
            self._pickup_code=None
            return package
        return None

class ParcelLocker:
    def __init__(self, lockers: list[Locker]):
        self.lockers=lockers

def insert_package(self, package: Package) -> Optional[int]:
    for locker in self.lockers:
        if locker.is_empty() and locker.size == package.size:
            return locker.put_package(package)
        return None

def receive_parcel_by_code(self, code: int) -> Optional[Package]:
    for locker in self.lockers:
        package=locker.take_package(code)
        if package is not None:
            return package
    return None

if __name__=="__main__":
    pass
